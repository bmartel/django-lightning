"""Background jobs and the SAQ worker configuration.

Run a worker with ``python -m saq app.tasks.settings`` (``just worker``).

SAQ is an asyncio job queue on Redis: jobs are plain ``async def`` functions that
can use the async ORM directly. Jobs get at-least-once delivery, so make them
idempotent; pass ``retries``/``retry_backoff``/``timeout`` to ``queue.enqueue``
for work that calls flaky external services.
"""

from saq import CronJob, Queue

from django_lightning.worker import setup_django, worker_settings

# The `saq` command imports this module directly, before Django is configured.
setup_django("config.settings")

from django.conf import settings as django_settings  # noqa: E402

queue = Queue.from_url(django_settings.REDIS_URL, name="lightning_jobs")


async def send_welcome_email(ctx, *, user_id: int):
    """Example job: look up a user and deliver a welcome notification."""
    from app.models import User

    user = await User.objects.filter(id=user_id, is_active=True).only("id", "email").afirst()
    if not user:
        return {"status": "skipped", "message": f"User {user_id} not found or inactive"}

    # Deliver here (email provider, webhook, ...). Keep it idempotent: the job may
    # run more than once if a worker dies mid-delivery.
    return {"status": "success", "user_id": user.id, "email": user.email}


async def cleanup_expired_sessions(ctx):
    """Cron job: delete expired rows from the database session store."""
    from django.contrib.sessions.models import Session
    from django.utils import timezone

    deleted, _ = await Session.objects.filter(expire_date__lt=timezone.now()).adelete()
    return {"status": "cleaned", "deleted": deleted}


# Jobs the developer MCP tool `enqueue_job` may trigger (DEBUG only).
MCP_ENQUEUEABLE_JOBS = ("send_welcome_email", "cleanup_expired_sessions")

settings = worker_settings(
    queue,
    functions=[send_welcome_email, cleanup_expired_sessions],
    cron_jobs=[CronJob(cleanup_expired_sessions, cron="17 * * * *", timeout=120, retries=3)],
    # Each running job that touches the ORM needs a database connection, so keep
    # this in line with DB_POOL_MAX_SIZE.
    concurrency=django_settings.WORKER_CONCURRENCY,
)
