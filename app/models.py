from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User model ready out of the box for django-lightning applications."""

    bio = models.TextField(blank=True, default="")
    avatar_url = models.URLField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_joined"]
        indexes = [
            models.Index(fields=["-date_joined"], name="user_date_joined_idx"),
        ]
        constraints = [
            # Enforce unique, indexed emails for real addresses while still allowing
            # multiple accounts with a blank email (a partial index also serves the
            # email lookup done at registration).
            models.UniqueConstraint(
                fields=["email"],
                condition=~models.Q(email=""),
                name="user_unique_email_when_set",
            ),
        ]

    def __str__(self):
        return self.username


class Tenant(models.Model):
    """Multi-tenancy Tenant model representing a workspace, project, or customer scope."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class TenantMember(models.Model):
    """Membership mapping connecting Users to Tenants with role-based access control."""

    ROLE_OWNER = "OWNER"
    ROLE_ADMIN = "ADMIN"
    ROLE_MEMBER = "MEMBER"

    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_ADMIN, "Admin"),
        (ROLE_MEMBER, "Member"),
    ]

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        "app.User", on_delete=models.CASCADE, related_name="tenant_memberships"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # The unique constraint already provides the (tenant, user) composite index,
        # so no explicit Index is needed (it would just duplicate write cost).
        unique_together = [("tenant", "user")]

    def __str__(self):
        return f"{self.user.username} -> {self.tenant.name} [{self.role}]"


class APIKey(models.Model):
    """API key for service-to-service and programmatic access.

    Only a keyed hash of the key is stored. Keys are long random strings, so a
    fast keyed hash (HMAC-SHA-256) is the right tool: it allows a single indexed
    lookup per request, where a deliberately slow password hash would add
    hundreds of milliseconds of CPU to every authenticated call for no benefit.
    """

    name = models.CharField(max_length=255)
    # First characters of the key, shown in listings so a key can be recognized.
    prefix = models.CharField(max_length=16, db_index=True)
    key_hash = models.CharField(max_length=128, unique=True)
    user = models.ForeignKey("app.User", on_delete=models.CASCADE, related_name="api_keys")
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "API key"

    def __str__(self):
        return f"APIKey {self.name} ({self.prefix}...)"
