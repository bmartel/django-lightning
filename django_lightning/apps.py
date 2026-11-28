from django.apps import AppConfig


class DjangoLightningConfig(AppConfig):
    name = "django_lightning"
    label = "django_lightning"
    verbose_name = "Django Lightning"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        # Registers the system checks reported by `manage.py check`.
        from django_lightning import checks  # noqa: F401
