import asyncio
import datetime as dt

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from app.models import User
from django_lightning.async_migrations.base import (
    _ASYNC_MIGRATIONS_REGISTRY,
    BaseAsyncMigration,
    discover_async_migrations,
    get_registered_async_migrations,
    register_async_migration,
)
from django_lightning.models import AsyncMigration
from django_lightning.worker import (
    process_pending_async_migrations,
    run_async_migration_task,
    worker_settings,
)


@pytest.fixture(autouse=True)
def _isolated_registry():
    """Migrations registered inside a test must not leak into other tests."""
    before = dict(_ASYNC_MIGRATIONS_REGISTRY)
    yield
    _ASYNC_MIGRATIONS_REGISTRY.clear()
    _ASYNC_MIGRATIONS_REGISTRY.update(before)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_async_migration_model_crud():
    """Test AsyncMigration model creation, status tracking, and __str__ output."""
    record = await AsyncMigration.objects.acreate(
        name="test_migration_01",
        status=AsyncMigration.STATUS_RUNNING,
        batch_size=200,
        total_count=1000,
        processed_count=500,
        started_at=timezone.now(),
    )

    assert record.id is not None
    assert record.status == AsyncMigration.STATUS_RUNNING
    assert "test_migration_01 [RUNNING] (500/1000)" in str(record)

    record.status = AsyncMigration.STATUS_COMPLETED
    record.processed_count = 1000
    record.completed_at = timezone.now()
    await record.asave()

    fetched = await AsyncMigration.objects.filter(name="test_migration_01").afirst()
    assert fetched is not None
    assert fetched.status == AsyncMigration.STATUS_COMPLETED
    assert fetched.processed_count == 1000


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_example_async_migration_run():
    """Test running 0001_example_backfill async migration on user records."""
    # Create test users with empty bio
    user1 = await User.objects.acreate(username="test_user1", email="user1@example.com", bio="")
    user2 = await User.objects.acreate(username="test_user2", email="user2@example.com", bio="")

    discover_async_migrations()
    registered = get_registered_async_migrations()
    assert "0001_example_backfill" in registered

    migration_cls = registered["0001_example_backfill"]
    instance = migration_cls()

    # Execute async migration
    record = await instance.run(override_batch_size=10)

    assert record.status == AsyncMigration.STATUS_COMPLETED
    assert record.processed_count >= 2

    # Verify user bios were updated
    u1 = await User.objects.filter(id=user1.id).afirst()
    u2 = await User.objects.filter(id=user2.id).afirst()
    assert u1.bio == "Standard Lightning Account"
    assert u2.bio == "Standard Lightning Account"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_resumed_migration_backfills_all_rows():
    """A migration resumed after a partial run must not be marked COMPLETED with rows left.

    Regression: get_total_count() on a shrinking filter returns only the *remaining* rows,
    so a naive `while processed < total_count` gate would skip the rest of the work.
    """
    # 5 users need backfilling; simulate a prior run that already processed 3 of them.
    for i in range(5):
        await User.objects.acreate(
            username=f"resume_user{i}", email=f"resume{i}@example.com", bio=""
        )

    migration_cls = get_registered_async_migrations()["0001_example_backfill"]

    # Pre-seed a RUNNING record as if a previous attempt processed 3 rows then crashed.
    # (Mark 3 users as already backfilled so only 2 remain for get_total_count().)
    processed_users = [u async for u in User.objects.filter(bio="")[:3]]
    await User.objects.filter(id__in=[u.id for u in processed_users]).aupdate(
        bio="Standard Lightning Account"
    )
    await AsyncMigration.objects.acreate(
        name="0001_example_backfill",
        status=AsyncMigration.STATUS_FAILED,  # a crashed prior attempt, eligible for reclaim
        batch_size=10,
        processed_count=3,
        total_count=5,
    )

    record = await migration_cls().run(override_batch_size=10)

    assert record.status == AsyncMigration.STATUS_COMPLETED
    # Every user must be backfilled — no row left with an empty bio.
    assert await User.objects.filter(bio="").acount() == 0
    # processed_count reflects the 2 rows this resumed run actually handled, on top of 3.
    assert record.processed_count == 5


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_completed_migration_not_rerun():
    """A COMPLETED migration is never re-run, even if new matching rows appear."""
    await AsyncMigration.objects.acreate(
        name="0001_example_backfill",
        status=AsyncMigration.STATUS_COMPLETED,
        processed_count=10,
        total_count=10,
    )
    await User.objects.acreate(username="late_user", email="late@example.com", bio="")

    migration_cls = get_registered_async_migrations()["0001_example_backfill"]
    record = await migration_cls().run()

    assert record.status == AsyncMigration.STATUS_COMPLETED
    # The late user's empty bio is left untouched because the migration is already done.
    late = await User.objects.filter(username="late_user").afirst()
    assert late.bio == ""


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_async_migration_failure_handling():
    """Test that exceptions during batch processing are caught and recorded properly."""

    @register_async_migration
    class FailingMigration(BaseAsyncMigration):
        name = "test_failing_migration"
        description = "Intentionally fails"

        async def get_total_count(self) -> int:
            return 100

        async def process_batch(self, offset: int, limit: int) -> int:
            raise RuntimeError("Database timeout during backfill")

    instance = FailingMigration()

    with pytest.raises(RuntimeError, match="Database timeout during backfill"):
        await instance.run()

    record = await AsyncMigration.objects.filter(name="test_failing_migration").afirst()
    assert record is not None
    assert record.status == AsyncMigration.STATUS_FAILED
    assert "Database timeout during backfill" in record.error_message


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_async_migrate_management_command(capsys):
    """Test running python manage.py async_migrate with --list and --run."""
    await User.objects.acreate(username="cmd_user", email="cmd@example.com", bio="")

    # Call management command --list
    call_command("async_migrate", list=True)
    captured = capsys.readouterr()
    assert "0001_example_backfill" in captured.out

    # Call management command --run
    call_command("async_migrate", run="0001_example_backfill")

    record = await AsyncMigration.objects.filter(name="0001_example_backfill").afirst()
    assert record is not None
    assert record.status == AsyncMigration.STATUS_COMPLETED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_run_async_migration_task_saq():
    """Test executing run_async_migration_task function directly."""
    await User.objects.acreate(username="task_user", email="task@example.com", bio="")

    result = await run_async_migration_task(None, migration_name="0001_example_backfill")
    assert result["status"] == AsyncMigration.STATUS_COMPLETED
    assert result["name"] == "0001_example_backfill"
    assert result["processed_count"] >= 1


@pytest.mark.django_db(transaction=True)
def test_run_async_migration_operation():
    """Test RunAsyncMigration Django migration operation."""
    from django_lightning.async_migrations.operations import RunAsyncMigration

    op = RunAsyncMigration("0001_example_backfill", sync=False)
    assert op.name == "0001_example_backfill"
    assert op.sync is False

    # Test deconstruct for Django migration serialization
    path, args, kwargs = op.deconstruct()
    assert "RunAsyncMigration" in path
    assert kwargs["name"] == "0001_example_backfill"

    # database_forwards registers the migration as PENDING for a background worker.
    from django.apps import apps
    from django.db import connection
    from django.db.migrations.state import ProjectState

    state = ProjectState.from_apps(apps)
    with connection.schema_editor() as editor:
        op.database_forwards("app", editor, state, state)
        # Applying the same operation twice (re-run migration) must not duplicate it.
        op.database_forwards("app", editor, state, state)
    records = list(AsyncMigration.objects.filter(name="0001_example_backfill"))
    assert len(records) == 1
    assert records[0].status == AsyncMigration.STATUS_PENDING
    assert records[0].batch_size == 500

    with pytest.raises(ValueError, match="unregistered"), connection.schema_editor() as editor:
        RunAsyncMigration("does_not_exist").database_forwards("app", editor, state, state)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_run_async_migration_sync_helper():
    """Test run_async_migration_sync helper function."""
    from django_lightning.async_migrations.base import run_async_migration_sync

    await User.objects.acreate(username="sync_user", email="sync@example.com", bio="")
    record = run_async_migration_sync("0001_example_backfill")
    assert record.status == AsyncMigration.STATUS_COMPLETED


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_async_migration_dependencies():
    """Test that missing dependencies defer execution safely."""

    @register_async_migration
    class DependentMigration(BaseAsyncMigration):
        name = "test_dependent_migration"
        description = "Requires unapplied Django migration"
        depends_on_django_migration = "app.9999_nonexistent_migration"

        async def get_total_count(self) -> int:
            return 10

        async def process_batch(self, offset: int, limit: int) -> int:
            return 10

    instance = DependentMigration()
    record = await instance.run()

    assert record.status == AsyncMigration.STATUS_DEFERRED
    assert "9999_nonexistent_migration" in record.error_message


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_worker_code_readiness_guard():
    """Test worker code readiness guard when worker encounters unknown migration."""
    result = await run_async_migration_task(
        None, migration_name="9999_future_migration_not_yet_in_code"
    )
    assert result["status"] == "deferred"
    assert "not registered in this worker's code" in result["message"]


class _CountingMigration(BaseAsyncMigration):
    """Processes `total` synthetic items, `limit` at a time."""

    total = 5
    calls: list[int]

    async def get_total_count(self) -> int:
        return self.total

    async def process_batch(self, offset: int, limit: int) -> int:
        type(self).calls.append(offset)
        return min(limit, max(self.total - offset, 0))


@pytest.mark.django_db(transaction=True)
async def test_cancelled_run_releases_its_claim_and_resumes():
    """A job timeout or worker shutdown must not leave the migration stuck RUNNING."""
    started = asyncio.Event()

    @register_async_migration
    class SlowMigration(BaseAsyncMigration):
        name = "test_slow_migration"
        blocked = True

        async def get_total_count(self) -> int:
            return 4

        async def process_batch(self, offset: int, limit: int) -> int:
            if offset >= 4:
                return 0
            if offset == 2 and type(self).blocked:
                started.set()
                await asyncio.sleep(3600)
            return 2

    task = asyncio.create_task(SlowMigration().run(override_batch_size=2))
    await asyncio.wait_for(started.wait(), timeout=5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    record = await AsyncMigration.objects.aget(name="test_slow_migration")
    assert record.status == AsyncMigration.STATUS_PENDING
    assert record.processed_count == 2  # the completed batch is checkpointed

    SlowMigration.blocked = False
    resumed = await SlowMigration().run(override_batch_size=2)
    assert resumed.status == AsyncMigration.STATUS_COMPLETED
    assert resumed.processed_count == 4


@pytest.mark.django_db(transaction=True)
async def test_only_one_concurrent_runner_wins_the_claim():
    @register_async_migration
    class Contended(_CountingMigration):
        name = "test_contended_migration"
        calls: list[int] = []

    results = await asyncio.gather(*(Contended().run(override_batch_size=2) for _ in range(5)))
    assert {r.status for r in results} <= {
        AsyncMigration.STATUS_COMPLETED,
        AsyncMigration.STATUS_RUNNING,
    }
    # Every offset was processed exactly once: no two runners worked the same batch.
    assert sorted(Contended.calls) == [0, 2, 4, 5]
    record = await AsyncMigration.objects.aget(name="test_contended_migration")
    assert (record.status, record.processed_count) == (AsyncMigration.STATUS_COMPLETED, 5)


@pytest.mark.django_db(transaction=True)
async def test_abandoned_running_migration_is_taken_over_only_when_stale():
    @register_async_migration
    class Abandoned(_CountingMigration):
        name = "test_abandoned_migration"
        calls: list[int] = []

    now = timezone.now()
    await AsyncMigration.objects.acreate(
        name="test_abandoned_migration",
        status=AsyncMigration.STATUS_RUNNING,
        processed_count=2,
        total_count=5,
        started_at=now,
        heartbeat_at=now,
    )

    # A live heartbeat means another worker owns it: do nothing.
    untouched = await Abandoned().run()
    assert untouched.status == AsyncMigration.STATUS_RUNNING
    assert Abandoned.calls == []

    # Once the heartbeat is older than the stale window the run is reclaimed and
    # continues from its checkpoint.
    await AsyncMigration.objects.filter(name="test_abandoned_migration").aupdate(
        heartbeat_at=now - dt.timedelta(hours=1)
    )
    reclaimed = await Abandoned().run(override_batch_size=2)
    assert reclaimed.status == AsyncMigration.STATUS_COMPLETED
    assert Abandoned.calls[0] == 2
    assert reclaimed.processed_count == 5


@pytest.mark.django_db(transaction=True)
async def test_dependency_on_incomplete_async_migration_defers():
    @register_async_migration
    class NeedsOther(_CountingMigration):
        name = "test_needs_other"
        calls: list[int] = []
        depends_on_async_migration = "test_the_other_one"

    record = await NeedsOther().run()
    assert record.status == AsyncMigration.STATUS_DEFERRED
    assert "test_the_other_one" in record.error_message

    await AsyncMigration.objects.acreate(
        name="test_the_other_one", status=AsyncMigration.STATUS_COMPLETED
    )
    record = await NeedsOther().run()
    assert record.status == AsyncMigration.STATUS_COMPLETED


def test_duplicate_names_are_rejected_but_reimport_is_idempotent():
    @register_async_migration
    class First(_CountingMigration):
        name = "test_duplicate_name"

    # Registering the very same class again (module re-import) is fine.
    assert register_async_migration(First) is First

    with pytest.raises(ValueError, match="already registered"):

        @register_async_migration
        class Second(_CountingMigration):
            name = "test_duplicate_name"

    with pytest.raises(ValueError, match="unique 'name'"):

        @register_async_migration
        class Nameless(_CountingMigration):
            pass


@pytest.mark.django_db(transaction=True)
async def test_command_exits_non_zero_when_a_migration_fails():
    @register_async_migration
    class Exploding(BaseAsyncMigration):
        name = "test_exploding_migration"

        async def get_total_count(self) -> int:
            return 1

        async def process_batch(self, offset: int, limit: int) -> int:
            raise RuntimeError("boom")

    with pytest.raises(CommandError, match="boom"):
        await asyncio.to_thread(call_command, "async_migrate", run="test_exploding_migration")
    with pytest.raises(CommandError, match="not found"):
        await asyncio.to_thread(call_command, "async_migrate", run="no_such_migration")
    with pytest.raises(CommandError, match="batch-size"):
        await asyncio.to_thread(
            call_command, "async_migrate", run="test_exploding_migration", batch_size=0
        )


class _FakeQueue:
    def __init__(self):
        self.enqueued = []
        self.accept = True

    async def enqueue(self, name, **kwargs):
        if not self.accept:
            return None  # what the queue returns for a duplicate key
        self.enqueued.append((name, kwargs))
        return object()


@pytest.mark.django_db(transaction=True)
async def test_scheduler_enqueues_pending_migrations_as_long_running_jobs():
    await AsyncMigration.objects.acreate(name="0001_example_backfill")
    await AsyncMigration.objects.acreate(name="not_in_this_code_version")
    await AsyncMigration.objects.acreate(
        name="already_done", status=AsyncMigration.STATUS_COMPLETED
    )

    queue = _FakeQueue()
    result = await process_pending_async_migrations({"queue": queue})

    assert result == {
        "processed_count": 1,
        "migrations": ["0001_example_backfill"],
        "already_queued": [],
    }
    name, kwargs = queue.enqueued[0]
    assert name == "run_async_migration_task"
    assert kwargs["migration_name"] == "0001_example_backfill"
    # Backfills outlive the queue's default 10 second job timeout by design...
    assert kwargs["timeout"] == 0
    # ...so liveness comes from a heartbeat: a job whose worker died is swept and
    # retried instead of holding its deduplication key forever.
    assert kwargs["heartbeat"] > 0
    assert kwargs["retries"] >= 1
    assert kwargs["key"] == "async-migration:0001_example_backfill"

    # A job that is already queued is reported as such, not as newly enqueued.
    queue.accept = False
    again = await process_pending_async_migrations({"queue": queue})
    assert again["migrations"] == []
    assert again["already_queued"] == ["0001_example_backfill"]


@pytest.mark.django_db(transaction=True)
async def test_job_forwards_the_keep_alive_to_the_queue():
    beats = []

    class Job:
        async def update(self):
            beats.append(1)

    @register_async_migration
    class Slow(BaseAsyncMigration):
        name = "test_slow_with_job"
        stale_after_seconds = 1  # keep-alive every 0.25 s

        async def get_total_count(self) -> int:
            return 1

        async def process_batch(self, offset: int, limit: int) -> int:
            if offset:
                return 0
            await asyncio.sleep(0.7)
            return 1

    result = await run_async_migration_task({"job": Job()}, migration_name="test_slow_with_job")
    assert result["status"] == AsyncMigration.STATUS_COMPLETED
    assert len(beats) >= 2


def test_worker_settings_are_accepted_by_the_saq_worker():
    """The settings dict must be valid `saq.Worker` keyword arguments."""
    from saq import CronJob, Queue, Worker

    async def job(ctx):
        return None

    queue = Queue.from_url("redis://localhost:6379/0", name="settings-test")
    settings = worker_settings(queue, functions=[job], cron_jobs=[CronJob(job, cron="* * * * *")])

    worker = Worker(**settings)
    assert worker.concurrency == settings["concurrency"]
    names = {getattr(f, "__name__", None) or f[0] for f in settings["functions"]}
    assert {"job", "run_async_migration_task", "process_pending_async_migrations"} <= names
    assert len(settings["cron_jobs"]) == 2
    assert settings["before_process"] is settings["after_process"]


def test_project_worker_settings_start_a_worker():
    from saq import Worker

    from app.tasks import settings

    Worker(**settings)


@pytest.mark.django_db(transaction=True)
async def test_a_slow_live_batch_is_not_taken_over():
    """One batch longer than the stale window must not look like a dead worker."""
    log = []

    @register_async_migration
    class SlowBatch(BaseAsyncMigration):
        name = "test_slow_live_batch"
        stale_after_seconds = 1

        async def get_total_count(self) -> int:
            return 2

        async def process_batch(self, offset: int, limit: int) -> int:
            if offset >= 2:
                return 0
            log.append(offset)
            await asyncio.sleep(1.6)  # longer than the stale window
            return 1

    first = asyncio.create_task(SlowBatch().run(override_batch_size=1))
    await asyncio.sleep(1.3)
    # A second runner arriving mid-batch finds a live heartbeat and backs off.
    second = await SlowBatch().run(override_batch_size=1)
    assert second.status == AsyncMigration.STATUS_RUNNING

    finished = await first
    assert finished.status == AsyncMigration.STATUS_COMPLETED
    assert log == [0, 1]  # each batch ran exactly once


@pytest.mark.django_db(transaction=True)
async def test_a_run_that_lost_ownership_stops_without_overwriting_its_successor():
    release = asyncio.Event()

    @register_async_migration
    class Stalled(BaseAsyncMigration):
        name = "test_stalled_owner"

        async def get_total_count(self) -> int:
            return 10

        async def process_batch(self, offset: int, limit: int) -> int:
            if offset == 0:
                await release.wait()
                return 5
            raise AssertionError("the superseded run must not process another batch")

    stalled = asyncio.create_task(Stalled().run(override_batch_size=5))
    await asyncio.sleep(0.1)
    # Another run takes the migration over (as after a stale heartbeat) and finishes it.
    await AsyncMigration.objects.filter(name="test_stalled_owner").aupdate(
        claim_token="successor", status=AsyncMigration.STATUS_COMPLETED, processed_count=10
    )
    release.set()

    result = await stalled
    assert result.status == AsyncMigration.STATUS_COMPLETED
    assert result.processed_count == 10  # the successor's progress, untouched
    assert result.claim_token == "successor"


@pytest.mark.django_db(transaction=True)
def test_admin_reset_never_touches_a_running_migration(rf, admin_user):
    from django.contrib import admin as django_admin
    from django.contrib.messages.storage.fallback import FallbackStorage

    from django_lightning.admin import AsyncMigrationAdmin

    now = timezone.now()
    AsyncMigration.objects.create(
        name="live", status=AsyncMigration.STATUS_RUNNING, heartbeat_at=now, claim_token="abc"
    )
    AsyncMigration.objects.create(name="broken", status=AsyncMigration.STATUS_FAILED)
    AsyncMigration.objects.create(name="done", status=AsyncMigration.STATUS_COMPLETED)

    request = rf.post("/")
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)
    model_admin = AsyncMigrationAdmin(AsyncMigration, django_admin.site)
    model_admin.mark_pending(request, AsyncMigration.objects.all())

    statuses = dict(AsyncMigration.objects.values_list("name", "status"))
    assert statuses == {"live": "RUNNING", "broken": "PENDING", "done": "COMPLETED"}
    assert AsyncMigration.objects.get(name="live").claim_token == "abc"


@pytest.mark.django_db(transaction=True)
def test_sync_operation_explains_a_missing_tracking_table(monkeypatch):
    from django.apps import apps
    from django.db import connection
    from django.db.migrations.state import ProjectState

    from django_lightning.async_migrations.operations import RunAsyncMigration

    state = ProjectState.from_apps(apps)
    monkeypatch.setattr(connection.introspection, "table_names", lambda *a, **k: ["app_user"])
    operation = RunAsyncMigration("0001_example_backfill", sync=True)
    with (
        pytest.raises(RuntimeError, match="django_lightning"),
        connection.schema_editor() as editor,
    ):
        operation.database_forwards("app", editor, state, state)
