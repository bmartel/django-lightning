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
