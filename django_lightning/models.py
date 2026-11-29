from django.db import models


class AsyncMigration(models.Model):
    """Progress record for a background data migration.

    One row per registered migration name. ``processed_count`` is a durable
    checkpoint, ``heartbeat_at`` proves a running worker is still alive, and
    ``status`` plus ``claim_token`` are the lock: only the run that atomically
    moved the row to ``RUNNING`` with its own token may record progress.
    """

    STATUS_PENDING = "PENDING"
    STATUS_RUNNING = "RUNNING"
    STATUS_DEFERRED = "DEFERRED"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running"),
        (STATUS_DEFERRED, "Deferred"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
    ]

    name = models.CharField(max_length=255, unique=True)
    # Value of ``claim_token`` when no run owns the row.
    UNCLAIMED = ""

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    batch_size = models.PositiveIntegerField(default=1000)
    processed_count = models.PositiveBigIntegerField(default=0)
    total_count = models.PositiveBigIntegerField(default=0)
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    # Identifies the run that currently owns the row. Every progress write is
    # conditional on it, so a run that lost ownership cannot overwrite its successor.
    # It is a random run identifier, not a credential.
    claim_token = models.CharField(max_length=32, blank=True, default="", editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "async migration"

    def __str__(self) -> str:
        return f"{self.name} [{self.status}] ({self.processed_count}/{self.total_count})"


class AdminSettings(models.Model):
    """Runtime settings of Lightning Admin, edited from the admin itself.

    There is one row (``pk=1``), created by the migration. Changing it takes
    effect on the next request and clears everything the admin had cached.
    """

    SINGLETON_PK = 1
    # Seconds a cached result is kept. 0 means "compute it every time".
    DURATIONS = [
        (0, "Off"),
        (30, "30 seconds"),
        (60, "1 minute"),
        (300, "5 minutes"),
        (900, "15 minutes"),
        (3600, "1 hour"),
        (86400, "1 day"),
    ]

    dashboard_cache_seconds = models.PositiveIntegerField(
        "home page cache",
        choices=DURATIONS,
        default=60,
        help_text=(
            "How long the home page keeps its model counts, activity and pinned charts "
            "before computing them again."
        ),
    )
    charts_cache_seconds = models.PositiveIntegerField(
        "Insights cache",
        choices=DURATIONS,
        default=60,
        help_text=(
            "How long a list page keeps the charts of its Insights panel for one "
            "combination of filters and search."
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "admin settings"
        verbose_name_plural = "admin settings"

    def __str__(self) -> str:
        return "Admin settings"

    def save(self, *args, **kwargs) -> None:
        self.pk = self.SINGLETON_PK
        super().save(*args, **kwargs)
        # New durations must not be judged against entries stored under old ones.
        from django_lightning.admin_ui import caching

        caching.invalidate()

    @classmethod
    def load(cls) -> "AdminSettings":
        """The settings in force: the stored row, or the defaults without one."""
        return cls.objects.filter(pk=cls.SINGLETON_PK).first() or cls(pk=cls.SINGLETON_PK)
