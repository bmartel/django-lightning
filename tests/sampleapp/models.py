"""Models used only by the test suite, covering every column type the engine renders."""

import base64

from django.db import models

from django_lightning.fields import UUID7Field, gen_uuid7


class EncodedTextField(models.TextField):
    """A field that transforms values in Python on the way out of the database."""

    def from_db_value(self, value, expression, connection):
        return None if value is None else base64.b64decode(value).decode()

    def get_prep_value(self, value):
        return None if value is None else base64.b64encode(str(value).encode()).decode()


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        app_label = "sampleapp"


class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        LIVE = "live", "Live"

    public_id = UUID7Field(unique=True)
    category = models.ForeignKey(
        Category, null=True, on_delete=models.SET_NULL, related_name="products"
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    weight = models.FloatField(null=True)
    quantity = models.IntegerField(default=0)
    views = models.BigIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    released_on = models.DateField(null=True)
    available_from = models.TimeField(null=True)
    created_at = models.DateTimeField()
    attributes = models.JSONField(default=dict)
    thumbnail = models.BinaryField(null=True)
    origin_ip = models.GenericIPAddressField(null=True)
    api_token = models.CharField(max_length=64, default="")

    class Meta:
        app_label = "sampleapp"


class Ticket(models.Model):
    id = models.UUIDField(primary_key=True, default=gen_uuid7, editable=False)
    title = models.CharField(max_length=100)
    # `type` is a reserved word in Rust: exercises raw identifiers in codegen.
    type = models.CharField(max_length=10, default="bug")

    class Meta:
        app_label = "sampleapp"


class Vault(models.Model):
    label = models.CharField(max_length=50)
    payload = EncodedTextField()

    class Meta:
        app_label = "sampleapp"


class Label(models.Model):
    """A model with a free-form string primary key."""

    code = models.CharField(max_length=40, primary_key=True)
    text = models.CharField(max_length=40, default="")

    class Meta:
        app_label = "sampleapp"
