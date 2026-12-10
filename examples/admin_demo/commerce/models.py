from __future__ import annotations

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from examples.admin_demo.catalog.models import Product


class Customer(models.Model):
    class Tier(models.TextChoices):
        STANDARD = "standard", "Standard"
        PLUS = "plus", "Plus"
        ENTERPRISE = "enterprise", "Enterprise"

    class Region(models.TextChoices):
        NORTH_AMERICA = "na", "North America"
        EUROPE = "eu", "Europe"
        ASIA_PACIFIC = "apac", "Asia-Pacific"
        LATIN_AMERICA = "latam", "Latin America"

    full_name = models.CharField(max_length=160, db_index=True)
    email = models.EmailField(unique=True)
    company = models.CharField(max_length=160, blank=True)
    tier = models.CharField(
        max_length=20,
        choices=Tier.choices,
        default=Tier.STANDARD,
        db_index=True,
    )
    region = models.CharField(
        max_length=20,
        choices=Region.choices,
        default=Region.NORTH_AMERICA,
        db_index=True,
    )
    is_verified = models.BooleanField(default=True, db_index=True)
    lifetime_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    notes = models.TextField(blank=True)
    joined_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ("-joined_at",)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.email})"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        REFUNDED = "refunded", "Refunded"

    class Channel(models.TextChoices):
        WEB = "web", "Online store"
        MOBILE = "mobile", "Mobile app"
        WHOLESALE = "wholesale", "Wholesale"
        POS = "pos", "Retail POS"

    class Priority(models.TextChoices):
        STANDARD = "standard", "Standard"
        EXPRESS = "express", "Express"
        OVERNIGHT = "overnight", "Overnight"

    order_number = models.CharField(max_length=32, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PAID,
        db_index=True,
    )
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.WEB,
        db_index=True,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.STANDARD,
        db_index=True,
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    is_gift = models.BooleanField(default=False, db_index=True)
    ship_by = models.DateField(null=True, blank=True, db_index=True)
    pickup_window = models.TimeField(null=True, blank=True)
    shipping_address = models.TextField(blank=True)
    fulfillment_notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    placed_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-placed_at",)

    def __str__(self) -> str:
        return self.order_number


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ("id",)

    def __str__(self) -> str:
        return f"{self.quantity} × {self.product.name}"

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class ShipmentEvent(models.Model):
    class EventStatus(models.TextChoices):
        LABEL_CREATED = "label_created", "Label created"
        PICKED_UP = "picked_up", "Picked up"
        IN_TRANSIT = "in_transit", "In transit"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for delivery"
        DELIVERED = "delivered", "Delivered"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="shipment_events")
    status = models.CharField(max_length=24, choices=EventStatus.choices)
    carrier = models.CharField(max_length=64, default="UPS Ground")
    location = models.CharField(max_length=120)
    recorded_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ("recorded_at",)

    def __str__(self) -> str:
        return f"{self.get_status_display()} — {self.location}"
