"""Example background data migration: backfill a default bio for existing users."""

from app.models import User
from django_lightning.async_migrations import BaseAsyncMigration, register_async_migration

DEFAULT_BIO = "Standard Lightning Account"


@register_async_migration
class BackfillUserMetadataMigration(BaseAsyncMigration):
    name = "0001_example_backfill"
    description = "Backfill a default bio for user accounts that have none."
    batch_size = 500

    async def get_total_count(self) -> int:
        return await User.objects.filter(bio="").acount()

    async def process_batch(self, offset: int, limit: int) -> int:
        # Select "rows still needing work" rather than paging by offset: processed
        # rows drop out of the filter, so the batch is naturally resumable.
        user_ids = [
            pk async for pk in User.objects.filter(bio="").values_list("id", flat=True)[:limit]
        ]
        if not user_ids:
            return 0
        # Re-check the condition in the UPDATE so a row edited since the SELECT is
        # not overwritten.
        updated = await User.objects.filter(id__in=user_ids, bio="").aupdate(bio=DEFAULT_BIO)
        # Report the rows examined so the loop always makes progress.
        return max(updated, len(user_ids))
