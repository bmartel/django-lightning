import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

User = get_user_model()


@pytest.mark.django_db
def test_seed_db_command(settings):
    settings.DEBUG = True
    initial_count = User.objects.count()
    call_command("seed_db", users=10)
    assert User.objects.count() == initial_count + 10

    # A second run creates another distinct batch rather than colliding.
    call_command("seed_db", users=10)
    assert User.objects.count() == initial_count + 20

    # Seeded accounts cannot be logged into unless a password was requested.
    assert not User.objects.filter(username__startswith="seed_").first().has_usable_password()


@pytest.mark.django_db
def test_seed_db_sets_a_shared_password_on_request(settings):
    settings.DEBUG = True
    call_command("seed_db", users=2, password="a-local-dev-password")
    seeded = User.objects.filter(username__startswith="seed_")
    assert all(user.check_password("a-local-dev-password") for user in seeded)


@pytest.mark.django_db
def test_seed_db_refuses_outside_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG"):
        call_command("seed_db", users=1)
    assert not User.objects.filter(username__startswith="seed_").exists()
    call_command("seed_db", users=1, force=True)
    assert User.objects.filter(username__startswith="seed_").count() == 1
