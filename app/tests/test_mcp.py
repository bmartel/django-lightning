import json

import pytest
from django_bolt import BoltAPI
from django_bolt.testing import TestClient

from app.models import User
from django_lightning.mcp import setup_mcp_server
from django_lightning.native import is_native_available
from django_lightning.profiling import UnsafeSQLError, validate_read_only_sql

# What a real MCP client sends: a loopback Host and both response content types.
LOCAL = {"Host": "localhost:8000", "Accept": "application/json, text/event-stream"}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test-client", "version": "1.0"},
    },
}


def _decode(response):
    """Decode a JSON or Server-Sent-Events MCP response into its JSON-RPC message."""
    payloads = [
        line[len("data:") :].strip()
        for line in response.text.splitlines()
        if line.startswith("data:") and line[len("data:") :].strip()
    ]
    return json.loads(payloads[-1]) if payloads else response.json()


@pytest.fixture
def mcp_api(settings):
    settings.DEBUG = True
    settings.ENABLE_MCP_SERVER = True
    api = BoltAPI()
    mcp = setup_mcp_server(api, queue=_FakeQueue(), enqueueable_jobs=("allowed_job",))
    return api, mcp


class _FakeQueue:
    def __init__(self):
        self.enqueued = []

    async def enqueue(self, name, **kwargs):
        self.enqueued.append((name, kwargs))

        class Job:
            id = "job-1"

        return Job()


def _tool(mcp, name):
    tool = mcp._tools[name]
    return getattr(tool, "fn", None) or getattr(tool, "func", None) or tool.handler


def test_mcp_initialize_from_localhost(mcp_api):
    api, _ = mcp_api
    response = TestClient(api).post("/mcp", json=INITIALIZE, headers=LOCAL)
    assert response.status_code == 200
    assert _decode(response)["result"]["serverInfo"]["name"] == "django-lightning-mcp"


@pytest.mark.parametrize(
    "headers",
    [
        {**LOCAL, "Host": "evil.example"},  # DNS rebinding: attacker domain -> 127.0.0.1
        {**LOCAL, "Origin": "https://evil.example"},  # a page on another site
        {**LOCAL, "Origin": "null"},
    ],
)
def test_mcp_rejects_requests_that_do_not_originate_locally(mcp_api, headers):
    api, _ = mcp_api
    response = TestClient(api).post("/mcp", json=INITIALIZE, headers=headers)
    assert response.status_code == 403


def test_mcp_allows_local_browser_origins(mcp_api):
    api, _ = mcp_api
    headers = {**LOCAL, "Origin": "http://localhost:8000"}
    assert TestClient(api).post("/mcp", json=INITIALIZE, headers=headers).status_code == 200


@pytest.mark.parametrize(("debug", "enabled"), [(False, True), (True, False), (False, False)])
def test_mcp_is_not_mounted_unless_debug_and_enabled(settings, debug, enabled):
    settings.DEBUG = debug
    settings.ENABLE_MCP_SERVER = enabled
    api = BoltAPI()
    assert setup_mcp_server(api) is None
    assert TestClient(api).post("/mcp", json=INITIALIZE, headers=LOCAL).status_code == 404


@pytest.mark.django_db(transaction=True)
async def test_mcp_tools(mcp_api):
    _, mcp = mcp_api
    await User.objects.acreate(username="mcp_user", email="mcp@example.com")

    assert (await _tool(mcp, "count_users")()) == {"count": 1}

    schema = await _tool(mcp, "inspect_db_schema")()
    tables = {model["db_table"] for model in schema["models"]}
    assert {"app_user", "app_tenant", "django_lightning_asyncmigration"} <= tables
    user_fields = next(m for m in schema["models"] if m["db_table"] == "app_user")["fields"]
    assert {"name": "email"}.items() <= next(f for f in user_fields if f["name"] == "email").items()

    plan = await _tool(mcp, "run_query_explain")("SELECT * FROM app_user WHERE email LIKE '%test%'")
    assert plan["is_scalable"] is False
    assert plan["detected_issues"]

    assert "migrations" in await _tool(mcp, "get_async_migration_status")()
    assert "compliance_rate_pct" in await _tool(mcp, "get_latency_metrics")()
    status = await _tool(mcp, "get_native_engine_status")()
    assert status["available"] is is_native_available()


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM app_user",
        "SELECT 1; DELETE FROM app_user",
        "SELECT 1; DROP TABLE app_user; --",
        "WITH gone AS (DELETE FROM app_user RETURNING id) SELECT * FROM gone",
        "UPDATE app_user SET is_superuser = true",
        "INSERT INTO app_user (username) VALUES ('x')",
        "DROP TABLE app_user",
        "COPY app_user TO '/tmp/users.csv'",
        "SET statement_timeout = 0",
        "",
        ";",
    ],
)
async def test_query_explain_refuses_anything_but_one_read_statement(mcp_api, sql):
    _, mcp = mcp_api
    await User.objects.acreate(username="survivor", email="survivor@example.com")

    with pytest.raises(UnsafeSQLError):
        validate_read_only_sql(sql)
    result = await _tool(mcp, "run_query_explain")(sql)
    assert "error" in result

    # Nothing was executed.
    assert await User.objects.filter(username="survivor", is_superuser=False).aexists()


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM app_user",
        "  select id from app_user where username = 'a' ;  ",
        "WITH recent AS (SELECT id FROM app_user) SELECT * FROM recent",
        "SELECT last_update, product_set FROM t",
    ],
)
def test_read_statements_are_accepted(sql):
    assert ";" not in validate_read_only_sql(sql)


async def test_enqueue_job_only_runs_allow_listed_jobs(mcp_api):
    _, mcp = mcp_api
    enqueue = _tool(mcp, "enqueue_job")

    denied = await enqueue("os_system_or_anything_else", {"cmd": "rm -rf /"})
    assert "not allow-listed" in denied["error"]

    allowed = await enqueue("allowed_job", {"user_id": 1})
    assert allowed == {"status": "enqueued", "job_id": "job-1", "function": "allowed_job"}


def test_enqueue_tool_is_absent_without_an_allow_list(settings):
    settings.DEBUG = True
    settings.ENABLE_MCP_SERVER = True
    mcp = setup_mcp_server(BoltAPI(), queue=_FakeQueue())
    assert "enqueue_job" not in mcp._tools
