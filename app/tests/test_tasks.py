import pytest

from app.models import User
from app.tasks import send_welcome_email


@pytest.mark.asyncio
async def test_send_welcome_email_task(db):
    user = await User.objects.acreate(
        username="taskuser",
        email="taskuser@example.com",
    )
    user.set_password("taskpass123")
    await user.asave()

    result = await send_welcome_email(ctx={}, user_id=user.id)
    assert result["status"] == "success"
    assert result["user_id"] == user.id
    assert result["email"] == "taskuser@example.com"


@pytest.mark.asyncio
async def test_send_welcome_email_nonexistent_user(db):
    result = await send_welcome_email(ctx={}, user_id=99999)
    assert result["status"] == "skipped"
    assert "not found" in result["message"]


@pytest.mark.django_db(transaction=True)
async def test_cleanup_expired_sessions_deletes_only_expired_rows():
    import datetime as dt

    from django.contrib.sessions.models import Session
    from django.utils import timezone

    from app.tasks import cleanup_expired_sessions

    now = timezone.now()
    await Session.objects.acreate(
        session_key="expired", session_data="x", expire_date=now - dt.timedelta(days=1)
    )
    await Session.objects.acreate(
        session_key="live", session_data="x", expire_date=now + dt.timedelta(days=1)
    )

    result = await cleanup_expired_sessions({})
    assert result == {"status": "cleaned", "deleted": 1}
    assert [s.session_key async for s in Session.objects.all()] == ["live"]
