"""`lightning_doctor`, `lightning_init` and the system checks."""

import json
from io import StringIO

import pytest
from django.core.checks import run_checks
from django.core.management import call_command
from django.core.management.base import CommandError

from django_lightning.management.commands import lightning_init


def _doctor(**options):
    out = StringIO()
    call_command("lightning_doctor", stdout=out, **options)
    return out.getvalue()


def test_doctor_reports_a_healthy_project():
    findings = json.loads(_doctor(json=True))
    by_area = {}
    for finding in findings:
        by_area.setdefault(finding["area"], []).append(finding)

    assert {"platform", "database", "models", "urls", "middleware", "settings"} <= set(by_area)
    assert not [f for f in findings if f["status"] == "fail"]
    assert any("django_lightning" in f["message"] for f in by_area["platform"])
    assert any("URL patterns" in f["message"] for f in by_area["urls"])
    # The human-readable form carries the same verdict.
    assert "0 failed" in _doctor()


def test_doctor_flags_production_misconfiguration(settings):
    settings.DEBUG = False
    settings.SECRET_KEY = "short"
    settings.ALLOWED_HOSTS = ["*"]
    findings = json.loads(_doctor(json=True))
    failures = [f["message"] for f in findings if f["status"] == "fail"]
    assert any("SECRET_KEY" in message for message in failures)
    assert any("ALLOWED_HOSTS" in message for message in failures)
    with pytest.raises(CommandError, match="failed"):
        _doctor(strict=True)


def test_doctor_explains_unsupported_and_unpooled_databases(settings):
    settings.DATABASES = {
        **settings.DATABASES,
        "legacy": {"ENGINE": "django.db.backends.mysql", "NAME": "legacy"},
        "replica": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "app",
            "CONN_MAX_AGE": 600,
        },
    }
    messages = {f["message"]: f for f in json.loads(_doctor(json=True))}
    mysql = next(m for m in messages if "'legacy'" in m)
    assert messages[mysql]["status"] == "warn"
    assert "ORM" in messages[mysql]["action"]
    unpooled = next(m for m in messages if "'replica'" in m and "without a pool" in m)
    assert messages[unpooled]["status"] == "warn"


def test_doctor_notes_fields_that_convert_in_python():
    findings = json.loads(_doctor(json=True))
    note = next(f for f in findings if "convert values in Python" in f["message"])
    assert "sampleapp.Vault.payload" in note["message"]
    assert note["status"] == "info"


def test_init_writes_an_entry_point_next_to_settings(tmp_path, monkeypatch, settings):
    package = tmp_path / "config"
    package.mkdir()
    fake_settings = package / "test_settings.py"
    fake_settings.write_text("", encoding="utf-8")

    class FakeModule:
        __file__ = str(fake_settings)

    monkeypatch.setattr(lightning_init.importlib, "import_module", lambda name: FakeModule)

    out = StringIO()
    call_command("lightning_init", dry_run=True, stdout=out)
    assert "api.mount_django" in out.getvalue()
    assert not (package / "api.py").exists()

    call_command("lightning_init", stdout=StringIO())
    generated = (package / "api.py").read_text(encoding="utf-8")
    compile(generated, "api.py", "exec")
    assert "register_health_routes(api)" in generated
    assert 'api.mount_django("/")' in generated

    with pytest.raises(CommandError, match="already exists"):
        call_command("lightning_init", stdout=StringIO())
    call_command("lightning_init", force=True, stdout=StringIO())


def _check_ids(**kwargs):
    return {message.id for message in run_checks(**kwargs)}


def test_system_checks_validate_lightning_settings(settings):
    settings.LIGHTNING = {"NATIVE_MAX_CONNECTIONS": 4}
    assert "django_lightning.W001" not in _check_ids()
    settings.LIGHTNING = {"NATIVE_MAX_CONECTIONS": 4}  # typo
    assert "django_lightning.W001" in _check_ids()
    settings.LIGHTNING = ["not", "a", "dict"]
    assert "django_lightning.E001" in _check_ids()


def test_system_checks_catch_unsafe_database_and_deploy_settings(settings):
    base = {"ENGINE": "django.db.backends.postgresql", "NAME": "app"}
    settings.DATABASES = {
        **settings.DATABASES,
        "pooled_wrong": {**base, "CONN_MAX_AGE": 60, "OPTIONS": {"pool": True}},
        "persistent": {**base, "CONN_MAX_AGE": 60},
        "fine": {**base, "CONN_MAX_AGE": 0, "OPTIONS": {"pool": {"max_size": 4}}},
    }
    ids = _check_ids()
    assert {"django_lightning.E002", "django_lightning.W002"} <= ids

    settings.ENABLE_MCP_SERVER = True
    settings.CORS_ALLOW_ALL_ORIGINS = True
    deploy_ids = _check_ids(include_deployment_checks=True)
    assert {"django_lightning.E003", "django_lightning.W003"} <= deploy_ids
    # Deployment-only checks stay quiet during normal development checks.
    assert "django_lightning.E003" not in ids
