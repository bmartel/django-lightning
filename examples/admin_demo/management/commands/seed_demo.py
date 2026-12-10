"""Populate the Lightning Admin demo project with realistic, deterministic data."""

from __future__ import annotations

import datetime
import random
from decimal import Decimal

from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from django_lightning.admin_ui import caching as admin_caching
from django_lightning.models import AsyncMigration
from examples.admin_demo.catalog.models import Category, Product, Tag
from examples.admin_demo.commerce.models import Customer, Order, OrderItem, ShipmentEvent
from examples.admin_demo.support.models import SupportTicket

User = get_user_model()

CATEGORIES = [
    ("Audio & Acoustics", None, True, 1, "Studio monitors, DACs, and precision headphones."),
    ("Workspace & Desk", None, True, 2, "Machined aluminum stands, task lighting, and mats."),
    ("Carry & Travel", None, True, 3, "Weatherproof packs, slings, and modular organizers."),
    ("Coffee & Brew", None, True, 4, "Precision grinders, gooseneck kettles, and scales."),
    ("Accessories", None, False, 5, "Cables, adapters, replacement tips, and care kits."),
    ("Desktop Audio", "Audio & Acoustics", False, 6, "Compact amplifiers and near-field speakers."),
    ("Task Lighting", "Workspace & Desk", False, 7, "High-CRI architectural lamps and light bars."),
]

TAGS = [
    "Bestseller",
    "New arrival",
    "Limited batch",
    "Eco-friendly",
    "Wholesale eligible",
    "Gift ready",
    "Hand-finished",
    "Staff pick",
    "Flagship",
]

PRODUCTS = [
    (
        "MRD-AUD-101",
        "Solis Reference Headphones",
        "Audio & Acoustics",
        "420.00",
        "175.00",
        48,
        "4.92",
        True,
    ),
    (
        "MRD-AUD-102",
        "Vektor USB-C Studio DAC",
        "Desktop Audio",
        "245.00",
        "98.00",
        31,
        "4.84",
        True,
    ),
    (
        "MRD-AUD-103",
        "Aether Closed-Back Monitors",
        "Audio & Acoustics",
        "310.00",
        "130.00",
        12,
        "4.76",
        False,
    ),
    (
        "MRD-AUD-104",
        "Kilo Portable Headphone Amp",
        "Desktop Audio",
        "185.00",
        "76.00",
        64,
        "4.68",
        False,
    ),
    (
        "MRD-AUD-105",
        "Pulse Planar In-Ear Monitors",
        "Audio & Acoustics",
        "290.00",
        "112.00",
        9,
        "4.89",
        True,
    ),
    (
        "MRD-AUD-106",
        "Aria Desk Bookshelf Pair",
        "Desktop Audio",
        "540.00",
        "240.00",
        18,
        "4.91",
        True,
    ),
    (
        "MRD-WRK-201",
        "Monolith Laptop Riser",
        "Workspace & Desk",
        "145.00",
        "52.00",
        86,
        "4.81",
        True,
    ),
    (
        "MRD-WRK-202",
        "Luma Architectural Desk Lamp",
        "Task Lighting",
        "260.00",
        "104.00",
        27,
        "4.88",
        True,
    ),
    (
        "MRD-WRK-203",
        "Merino Felt Desk Mat (Large)",
        "Workspace & Desk",
        "78.00",
        "26.00",
        140,
        "4.72",
        False,
    ),
    (
        "MRD-WRK-204",
        "Halo Monitor Light Bar",
        "Task Lighting",
        "135.00",
        "49.00",
        53,
        "4.79",
        False,
    ),
    (
        "MRD-WRK-205",
        "Arc Dual-Monitor Arm",
        "Workspace & Desk",
        "220.00",
        "88.00",
        11,
        "4.65",
        False,
    ),
    (
        "MRD-WRK-206",
        "Walnut Mechanical Wrist Rest",
        "Workspace & Desk",
        "64.00",
        "22.00",
        92,
        "4.74",
        False,
    ),
    (
        "MRD-WRK-207",
        "Grid Under-Desk Cable Tray",
        "Workspace & Desk",
        "89.00",
        "31.00",
        0,
        "4.58",
        False,
    ),
    (
        "MRD-CRY-301",
        "Transit 24L Weatherproof Pack",
        "Carry & Travel",
        "285.00",
        "118.00",
        42,
        "4.90",
        True,
    ),
    (
        "MRD-CRY-302",
        "Nomad Tech Folio Organizer",
        "Carry & Travel",
        "95.00",
        "34.00",
        115,
        "4.82",
        False,
    ),
    (
        "MRD-CRY-303",
        "Field 7L Everyday Sling",
        "Carry & Travel",
        "140.00",
        "56.00",
        67,
        "4.77",
        False,
    ),
    (
        "MRD-CRY-304",
        "Voyager Carry-On Spinner",
        "Carry & Travel",
        "460.00",
        "195.00",
        14,
        "4.85",
        True,
    ),
    ("MRD-CRY-305", "Waxed Canvas Dopp Kit", "Carry & Travel", "68.00", "24.00", 83, "4.69", False),
    (
        "MRD-CRY-306",
        "Alpine Passport Wallet",
        "Carry & Travel",
        "72.00",
        "25.00",
        59,
        "4.64",
        False,
    ),
    (
        "MRD-COF-401",
        "Apex Flat-Burr Grinder",
        "Coffee & Brew",
        "395.00",
        "168.00",
        22,
        "4.94",
        True,
    ),
    (
        "MRD-COF-402",
        "Stagg-Line Precision Kettle",
        "Coffee & Brew",
        "175.00",
        "72.00",
        49,
        "4.86",
        True,
    ),
    ("MRD-COF-403", "Tempo 0.1g Brew Scale", "Coffee & Brew", "110.00", "41.00", 77, "4.83", False),
    (
        "MRD-COF-404",
        "Ceramic Pour-Over Dripper",
        "Coffee & Brew",
        "48.00",
        "16.00",
        132,
        "4.78",
        False,
    ),
    (
        "MRD-COF-405",
        "Thermal Double-Wall Carafe",
        "Coffee & Brew",
        "62.00",
        "21.00",
        8,
        "4.71",
        False,
    ),
    ("MRD-COF-406", "Vacuum Bean Canister", "Coffee & Brew", "54.00", "19.00", 0, "4.66", False),
    (
        "MRD-ACC-501",
        "Braided Thunderbolt 4 Cable",
        "Accessories",
        "42.00",
        "14.00",
        210,
        "4.80",
        False,
    ),
    ("MRD-ACC-502", "GaN 140W Travel Charger", "Accessories", "118.00", "46.00", 94, "4.87", True),
    (
        "MRD-ACC-503",
        "Balanced 4.4mm Audio Cable",
        "Accessories",
        "58.00",
        "18.00",
        61,
        "4.73",
        False,
    ),
    (
        "MRD-ACC-504",
        "Memory Foam Ear Pads (Pair)",
        "Accessories",
        "36.00",
        "11.00",
        125,
        "4.62",
        False,
    ),
    ("MRD-ACC-505", "Leather Care Balm Tin", "Accessories", "28.00", "9.00", 88, "4.70", False),
]

FIRST_NAMES = [
    "Clara",
    "Liam",
    "Hannah",
    "Mateo",
    "Sora",
    "Nadia",
    "Owen",
    "Maya",
    "Daniel",
    "Chloe",
    "Amir",
    "Freya",
    "Lucas",
    "Zoe",
    "Kenji",
    "Sofia",
    "Ethan",
    "Aisha",
    "Julian",
    "Nora",
    "Leo",
    "Tessa",
    "Rohan",
    "Grace",
    "Samuel",
    "Camille",
    "Hector",
    "Mina",
    "Arthur",
    "Isabel",
]

LAST_NAMES = [
    "Lindqvist",
    "Patel",
    "O'Connor",
    "Nakamura",
    "Bianchi",
    "Moreau",
    "Kowalski",
    "Alvarez",
    "Haddad",
    "Thornton",
    "Kim",
    "van Dijk",
    "Costa",
    "mensah",
    "Richter",
    "Silva",
    "Bennett",
    "Sato",
    "Dupont",
    "Vargas",
    "Nielsen",
    "Chatterjee",
    "Sullivan",
    "Park",
    "Rossi",
    "Gallagher",
    "Cho",
    "Novak",
]

COMPANIES = [
    "Northstar Studio",
    "Kestrel Design Co.",
    "Harbor & Pine",
    "Solstice Labs",
    "Vanguard Sound",
    "Redwood Coffee Co.",
    "Aperture Media",
    "Cinder Architecture",
    "Beacon Creative",
    "Atlas Collective",
    "Folio Press",
    "Cascade Engineering",
    "",
    "",
    "",
    "",
    "",
    "",
]

CITIES = [
    ("Portland, OR", "742 NW Flanders St, Portland, OR 97209"),
    ("Seattle, WA", "1205 Western Ave, Suite 410, Seattle, WA 98101"),
    ("Brooklyn, NY", "88 Wythe Ave, Apt 6B, Brooklyn, NY 11249"),
    ("Austin, TX", "2104 E Cesar Chavez St, Austin, TX 78702"),
    ("Chicago, IL", "915 W Fulton Market, Chicago, IL 60607"),
    ("Denver, CO", "1640 Blake St, Suite 220, Denver, CO 80202"),
    ("San Francisco, CA", "548 Market St, San Francisco, CA 94104"),
    ("Toronto, ON", "401 Richmond St W, Toronto, ON M5V 3A8"),
    ("London, UK", "42 Redchurch St, Shoreditch, London E2 7DP"),
    ("Amsterdam, NL", "Keizersgracht 482, 1017 EG Amsterdam"),
]

TICKET_SUBJECTS = [
    ("shipping", "Package delayed at regional distribution hub"),
    ("shipping", "Request to update delivery address before dispatch"),
    ("shipping", "Missing tracking scan after carrier pickup"),
    ("billing", "Need updated VAT invoice for accounting"),
    ("billing", "Duplicate authorization hold on corporate card"),
    ("billing", "Apply wholesale tier discount to recent order"),
    ("product", "Studio monitor calibration guide for Vektor USB-C DAC"),
    ("product", "Replacement ear pads compatibility question"),
    ("product", "Burr alignment calibration for Apex Grinder"),
    ("account", "Add secondary buyer to enterprise workspace"),
    ("account", "Unable to reset two-factor recovery codes"),
]


class Command(BaseCommand):
    help = "Seed the Lightning Admin demo project with realistic showcase data."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Clear existing demo records before seeding.",
        )
        parser.add_argument(
            "--username",
            default="admin",
            help="Superuser username to create or update (default: admin).",
        )
        parser.add_argument(
            "--password",
            default="admin",
            help="Superuser password for the local demo account (default: admin).",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        rng = random.Random(42)  # noqa: S311 - deterministic synthetic demo data
        now = timezone.now()
        today = timezone.localdate()

        if options["reset"]:
            LogEntry.objects.all().delete()
            SupportTicket.objects.all().delete()
            ShipmentEvent.objects.all().delete()
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            Customer.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            Tag.objects.all().delete()
            AsyncMigration.objects.all().delete()

        # 1. Users & Groups
        ops_group, _ = Group.objects.get_or_create(name="Operations")
        support_group, _ = Group.objects.get_or_create(name="Customer Support")

        admin_user, created = User.objects.get_or_create(
            username=options["username"],
            defaults={
                "email": "elena.vance@meridian.example",
                "first_name": "Elena",
                "last_name": "Vance",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password(options["password"])
        admin_user.save()

        staff_users = [admin_user]
        for uname, first, last, email, grp in (
            ("marcus.chen", "Marcus", "Chen", "marcus.chen@meridian.example", ops_group),
            ("priya.nair", "Priya", "Nair", "priya.nair@meridian.example", support_group),
            ("david.okafor", "David", "Okafor", "david.okafor@meridian.example", support_group),
        ):
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    "email": email,
                    "first_name": first,
                    "last_name": last,
                    "is_staff": True,
                    "is_superuser": False,
                },
            )
            if u_created:
                u.set_unusable_password()
                u.save()
            u.groups.add(grp)
            staff_users.append(u)

        if Product.objects.exists() and not options["reset"]:
            self.stdout.write(
                self.style.WARNING("Demo data already present. Pass --reset to re-seed cleanly.")
            )
            return

        # 2. Categories & Tags
        categories: dict[str, Category] = {}
        for name, parent_name, featured, order_idx, desc in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={
                    "slug": slugify(name),
                    "parent": categories.get(parent_name) if parent_name else None,
                    "is_featured": featured,
                    "display_order": order_idx,
                    "description": desc,
                },
            )
            categories[name] = cat

        tags = [Tag.objects.get_or_create(name=t, defaults={"slug": slugify(t)})[0] for t in TAGS]

        # 3. Products
        products: list[Product] = []
        for idx, (sku, name, cat_name, price, cost, stock, rating, featured) in enumerate(PRODUCTS):
            if stock == 0:
                status = Product.Status.ARCHIVED if idx % 2 else Product.Status.LOW_STOCK
            elif stock <= 15:
                status = Product.Status.LOW_STOCK
            elif idx == len(PRODUCTS) - 1:
                status = Product.Status.DRAFT
            else:
                status = Product.Status.ACTIVE

            launch = today - datetime.timedelta(days=rng.randint(15, 290))
            fulfillment = (
                Product.FulfillmentType.PICKUP if idx % 9 == 0 else Product.FulfillmentType.SHIPPED
            )
            prod = Product.objects.create(
                sku=sku,
                name=name,
                slug=slugify(name),
                category=categories[cat_name],
                status=status,
                fulfillment_type=fulfillment,
                price=Decimal(price),
                cost=Decimal(cost),
                stock_quantity=stock,
                rating=Decimal(rating),
                is_featured=featured,
                launch_date=launch,
                description=(
                    f"{name} engineered for daily studio and home workflows. "
                    "Backed by a two-year hardware warranty and serviceable components."
                ),
                metadata={
                    "warranty_months": 24,
                    "origin": rng.choice(["Portland", "Osaka", "Copenhagen", "Zurich"]),
                    "weight_grams": rng.randint(140, 2400),
                    "recyclable_packaging": True,
                },
            )
            picked_tags = rng.sample(tags, k=rng.randint(1, 3))
            prod.tags.set(picked_tags)
            products.append(prod)

        # 4. Customers
        customers: list[Customer] = []
        used_emails: set[str] = set()
        tiers = (
            [Customer.Tier.STANDARD] * 5 + [Customer.Tier.PLUS] * 3 + [Customer.Tier.ENTERPRISE] * 2
        )
        regions = [
            Customer.Region.NORTH_AMERICA,
            Customer.Region.NORTH_AMERICA,
            Customer.Region.NORTH_AMERICA,
            Customer.Region.EUROPE,
            Customer.Region.EUROPE,
            Customer.Region.ASIA_PACIFIC,
            Customer.Region.LATIN_AMERICA,
        ]
        for i in range(85):
            first = FIRST_NAMES[i % len(FIRST_NAMES)]
            last = LAST_NAMES[(i * 7 + 3) % len(LAST_NAMES)].capitalize()
            full_name = f"{first} {last}"
            email_base = slugify(f"{first}.{last}").replace("-", ".")
            email = f"{email_base}@customer.example"
            if email in used_emails:
                email = f"{email_base}{i}@customer.example"
            used_emails.add(email)
            joined = now - datetime.timedelta(
                days=rng.randint(1, 180),
                hours=rng.randint(0, 23),
                minutes=rng.randint(0, 59),
            )
            customers.append(
                Customer(
                    full_name=full_name,
                    email=email,
                    company=rng.choice(COMPANIES),
                    tier=rng.choice(tiers),
                    region=rng.choice(regions),
                    is_verified=rng.random() > 0.08,
                    notes="VIP repeat buyer." if i % 11 == 0 else "",
                    joined_at=joined,
                )
            )
        Customer.objects.bulk_create(customers)
        customers = list(Customer.objects.all())

        # 5. Orders over the last 84 days with organic growth + weekday curve
        channels = [
            Order.Channel.WEB,
            Order.Channel.WEB,
            Order.Channel.WEB,
            Order.Channel.MOBILE,
            Order.Channel.MOBILE,
            Order.Channel.WHOLESALE,
            Order.Channel.POS,
        ]
        priorities = [
            Order.Priority.STANDARD,
            Order.Priority.STANDARD,
            Order.Priority.STANDARD,
            Order.Priority.EXPRESS,
            Order.Priority.OVERNIGHT,
        ]
        orders: list[Order] = []
        ltv_by_customer: dict[int, Decimal] = {}
        order_seq = 1001

        # Anchor the series on full calendar days ending yesterday (plus flagship order today)
        # so partial-day/partial-week endpoints never look artificially cliff-dropped.
        for days_ago in range(83, -1, -1):
            day = today - datetime.timedelta(days=days_ago)
            # Gentle upward trend across 12 weeks, slightly quieter on weekends
            trend = 2.4 + (83 - days_ago) * 0.045
            weekday_factor = 0.78 if day.weekday() >= 5 else 1.12
            daily_count = max(2, int(round(trend * weekday_factor + rng.uniform(-0.8, 1.4))))

            for seq_in_day in range(daily_count):
                customer = rng.choice(customers)
                if days_ago == 0:
                    # Keep today's orders within elapsed time so timestamps stay in the past.
                    minutes_back = rng.randint(5, max(10, min(90, now.hour * 60 + now.minute - 5)))
                    placed_at = now - datetime.timedelta(minutes=minutes_back + seq_in_day * 3)
                else:
                    placed_at = timezone.make_aware(
                        datetime.datetime.combine(
                            day,
                            datetime.time(
                                hour=rng.randint(8, 21),
                                minute=rng.randint(0, 59),
                            ),
                        ),
                        timezone.get_current_timezone(),
                    )

                if days_ago > 7:
                    status = rng.choices(
                        [Order.Status.DELIVERED, Order.Status.REFUNDED],
                        weights=[93, 7],
                    )[0]
                elif days_ago > 2:
                    status = rng.choices(
                        [Order.Status.DELIVERED, Order.Status.SHIPPED, Order.Status.PROCESSING],
                        weights=[45, 40, 15],
                    )[0]
                else:
                    status = rng.choices(
                        [
                            Order.Status.PAID,
                            Order.Status.PROCESSING,
                            Order.Status.PENDING,
                            Order.Status.SHIPPED,
                        ],
                        weights=[35, 35, 18, 12],
                    )[0]

                city_name, addr = rng.choice(CITIES)
                line_products = rng.sample(products, k=rng.randint(1, 3))
                subtotal = Decimal("0.00")
                item_specs: list[tuple[Product, int, Decimal]] = []
                for p in line_products:
                    qty = rng.choices([1, 2, 3], weights=[72, 21, 7])[0]
                    subtotal += p.price * qty
                    item_specs.append((p, qty, p.price))
                tax = (subtotal * Decimal("0.0825")).quantize(Decimal("0.01"))
                total = subtotal + tax

                order = Order.objects.create(
                    order_number=f"ORD-{day.year}-{order_seq}",
                    customer=customer,
                    status=status,
                    channel=rng.choice(channels),
                    priority=rng.choice(priorities),
                    subtotal=subtotal,
                    tax=tax,
                    total=total,
                    is_gift=rng.random() < 0.16,
                    ship_by=day + datetime.timedelta(days=2),
                    pickup_window=datetime.time(hour=rng.choice([10, 13, 15, 17]), minute=0),
                    shipping_address=addr,
                    fulfillment_notes=(
                        "Signature required upon delivery." if total >= Decimal("400.00") else ""
                    ),
                    metadata={
                        "warehouse": "PDX-01" if order_seq % 2 == 0 else "EWR-02",
                        "insured": total >= Decimal("250.00"),
                        "promo_applied": order_seq % 5 == 0,
                    },
                    placed_at=placed_at,
                )
                OrderItem.objects.bulk_create(
                    [
                        OrderItem(order=order, product=p, quantity=q, unit_price=up)
                        for p, q, up in item_specs
                    ]
                )
                if status in (Order.Status.SHIPPED, Order.Status.DELIVERED):
                    events = [
                        ShipmentEvent(
                            order=order,
                            status=ShipmentEvent.EventStatus.LABEL_CREATED,
                            carrier="UPS Ground",
                            location="Portland, OR",
                            recorded_at=placed_at + datetime.timedelta(hours=3),
                            note="Shipping label printed at fulfillment center.",
                        ),
                        ShipmentEvent(
                            order=order,
                            status=ShipmentEvent.EventStatus.IN_TRANSIT,
                            carrier="UPS Ground",
                            location=city_name,
                            recorded_at=placed_at + datetime.timedelta(days=1, hours=6),
                            note="Arrived at destination regional sort facility.",
                        ),
                    ]
                    if status == Order.Status.DELIVERED:
                        events.append(
                            ShipmentEvent(
                                order=order,
                                status=ShipmentEvent.EventStatus.DELIVERED,
                                carrier="UPS Ground",
                                location=city_name,
                                recorded_at=placed_at + datetime.timedelta(days=2, hours=5),
                                note="Delivered to front reception.",
                            )
                        )
                    ShipmentEvent.objects.bulk_create(events)

                ltv_by_customer[customer.pk] = (
                    ltv_by_customer.get(customer.pk, Decimal("0.00")) + total
                )
                orders.append(order)
                order_seq += 1

        # Create one especially rich flagship order at the top for Change Form showcase
        flagship_customer = (
            Customer.objects.filter(company="Northstar Studio").first()
            or Customer.objects.filter(tier=Customer.Tier.ENTERPRISE).first()
            or customers[0]
        )
        flagship_items = [
            (products[0], 1, products[0].price),  # Solis Reference Headphones
            (products[1], 1, products[1].price),  # Vektor USB-C Studio DAC
            (products[7], 2, products[7].price),  # Luma Architectural Desk Lamp
        ]
        f_subtotal = sum((p.price * q for p, q, _ in flagship_items), Decimal("0.00"))
        f_tax = (f_subtotal * Decimal("0.0825")).quantize(Decimal("0.01"))
        f_total = f_subtotal + f_tax
        flagship_order = Order.objects.create(
            order_number=f"ORD-{today.year}-{order_seq}",
            customer=flagship_customer,
            status=Order.Status.SHIPPED,
            channel=Order.Channel.WHOLESALE,
            priority=Order.Priority.EXPRESS,
            subtotal=f_subtotal,
            tax=f_tax,
            total=f_total,
            is_gift=True,
            ship_by=today + datetime.timedelta(days=1),
            pickup_window=datetime.time(hour=14, minute=30),
            shipping_address="401 Richmond St W, Suite 340\nToronto, ON M5V 3A8\nCanada",
            fulfillment_notes=(
                "Include studio calibration cards and gift note for Q4 studio launch."
            ),
            metadata={
                "warehouse": "PDX-01",
                "insured": True,
                "customs_declaration": "COMMERCIAL-SAMPLE-CLEAR",
                "account_rep": "elena.vance",
            },
            placed_at=now - datetime.timedelta(hours=18),
        )
        OrderItem.objects.bulk_create(
            [
                OrderItem(order=flagship_order, product=p, quantity=q, unit_price=up)
                for p, q, up in flagship_items
            ]
        )
        ShipmentEvent.objects.bulk_create(
            [
                ShipmentEvent(
                    order=flagship_order,
                    status=ShipmentEvent.EventStatus.LABEL_CREATED,
                    carrier="DHL Express",
                    location="Portland, OR",
                    recorded_at=now - datetime.timedelta(hours=15),
                    note="Commercial invoice verified and palletized.",
                ),
                ShipmentEvent(
                    order=flagship_order,
                    status=ShipmentEvent.EventStatus.IN_TRANSIT,
                    carrier="DHL Express",
                    location="Cincinnati Hub, OH",
                    recorded_at=now - datetime.timedelta(hours=6),
                    note="Cleared export customs; scheduled for morning arrival.",
                ),
            ]
        )
        orders.append(flagship_order)
        ltv_by_customer[flagship_customer.pk] = (
            ltv_by_customer.get(flagship_customer.pk, Decimal("0.00")) + f_total
        )

        # Update customer lifetime values
        for c in customers:
            c.lifetime_value = ltv_by_customer.get(c.pk, Decimal("0.00"))
        Customer.objects.bulk_update(customers, ["lifetime_value"])

        # 6. Support Tickets
        ticket_statuses = [
            SupportTicket.Status.OPEN,
            SupportTicket.Status.IN_PROGRESS,
            SupportTicket.Status.WAITING,
            SupportTicket.Status.RESOLVED,
            SupportTicket.Status.RESOLVED,
        ]
        ticket_priorities = [
            SupportTicket.Priority.LOW,
            SupportTicket.Priority.NORMAL,
            SupportTicket.Priority.NORMAL,
            SupportTicket.Priority.HIGH,
            SupportTicket.Priority.URGENT,
        ]
        tickets: list[SupportTicket] = []
        for idx in range(44):
            cat, subject = TICKET_SUBJECTS[idx % len(TICKET_SUBJECTS)]
            related_order = rng.choice(orders[-120:])
            created_at = now - datetime.timedelta(
                days=rng.randint(0, 29),
                hours=rng.randint(0, 22),
            )
            status = rng.choice(ticket_statuses)
            resolved_at = (
                created_at + datetime.timedelta(hours=rng.randint(2, 36))
                if status == SupportTicket.Status.RESOLVED
                else None
            )
            if resolved_at and resolved_at > now:
                resolved_at = now - datetime.timedelta(minutes=20)
            tickets.append(
                SupportTicket(
                    reference=f"SUP-{2401 + idx}",
                    subject=subject,
                    customer=related_order.customer,
                    order=related_order,
                    category=cat,
                    status=status,
                    priority=rng.choice(ticket_priorities),
                    assigned_to=rng.choice(staff_users),
                    is_escalated=(idx % 8 == 0),
                    summary=(
                        f"Customer inquired regarding {related_order.order_number}. "
                        "Operations verified carrier scans and replied with next steps."
                    ),
                    created_at=created_at,
                    resolved_at=resolved_at,
                )
            )
        SupportTicket.objects.bulk_create(tickets)

        # 7. Background Async Migrations (shows django_lightning app populated)
        AsyncMigration.objects.bulk_create(
            [
                AsyncMigration(
                    name="2026_01_backfill_customer_ltv",
                    status=AsyncMigration.STATUS_COMPLETED,
                    processed_count=48200,
                    total_count=48200,
                    batch_size=1000,
                    started_at=now - datetime.timedelta(days=21),
                    completed_at=now - datetime.timedelta(days=21) + datetime.timedelta(minutes=14),
                ),
                AsyncMigration(
                    name="2026_02_normalize_product_skus",
                    status=AsyncMigration.STATUS_COMPLETED,
                    processed_count=12450,
                    total_count=12450,
                    batch_size=500,
                    started_at=now - datetime.timedelta(days=11),
                    completed_at=now - datetime.timedelta(days=11) + datetime.timedelta(minutes=4),
                ),
                AsyncMigration(
                    name="2026_03_reindex_order_search_vectors",
                    status=AsyncMigration.STATUS_COMPLETED,
                    processed_count=96400,
                    total_count=96400,
                    batch_size=2000,
                    started_at=now - datetime.timedelta(days=3),
                    completed_at=now - datetime.timedelta(days=3) + datetime.timedelta(minutes=22),
                ),
                AsyncMigration(
                    name="2026_04_archive_legacy_draft_carts",
                    status=AsyncMigration.STATUS_PENDING,
                    processed_count=0,
                    total_count=18500,
                    batch_size=1000,
                ),
            ]
        )

        # 8. Admin LogEntries over the last 30 days (Dashboard Activity + Recent Actions + History)
        order_ct = ContentType.objects.get_for_model(Order)
        product_ct = ContentType.objects.get_for_model(Product)
        customer_ct = ContentType.objects.get_for_model(Customer)
        ticket_ct = ContentType.objects.get_for_model(SupportTicket)

        log_entries: list[LogEntry] = []
        for days_ago in range(29, 0, -1):
            entry_count = rng.randint(2, 7)
            for _ in range(entry_count):
                action_time = now - datetime.timedelta(
                    days=days_ago,
                    hours=rng.randint(1, 14),
                    minutes=rng.randint(0, 59),
                )
                flag = rng.choices([ADDITION, CHANGE, DELETION], weights=[35, 55, 10])[0]
                target_kind = rng.choice(["order", "product", "customer", "ticket"])
                if target_kind == "order":
                    obj = rng.choice(orders[-80:])
                    ct = order_ct
                    msg = "Updated fulfillment status." if flag == CHANGE else "Created order."
                elif target_kind == "product":
                    obj = rng.choice(products)
                    ct = product_ct
                    msg = (
                        "Adjusted inventory count and pricing." if flag == CHANGE else "Added SKU."
                    )
                elif target_kind == "customer":
                    obj = rng.choice(customers)
                    ct = customer_ct
                    msg = "Verified enterprise billing profile."
                else:
                    obj = rng.choice(tickets)
                    ct = ticket_ct
                    msg = "Assigned ticket to support engineer."
                log_entries.append(
                    LogEntry(
                        action_time=action_time,
                        user=rng.choice(staff_users),
                        content_type=ct,
                        object_id=str(obj.pk),
                        object_repr=str(obj)[:200],
                        action_flag=flag,
                        change_message=msg,
                    )
                )

        # Recent crisp actions by Elena (admin_user) + history for the flagship order
        recent_specs = [
            (
                now - datetime.timedelta(minutes=12),
                order_ct,
                flagship_order,
                CHANGE,
                '[{"changed": {"fields": ["Status", "Fulfillment notes"]}}, '
                '{"added": {"name": "shipment event", '
                '"object": "In transit — Cincinnati Hub, OH"}}]',
            ),
            (
                now - datetime.timedelta(minutes=48),
                product_ct,
                products[0],
                CHANGE,
                '[{"changed": {"fields": ["Stock quantity", "Is featured"]}}]',
            ),
            (
                now - datetime.timedelta(hours=2, minutes=15),
                ticket_ct,
                tickets[0],
                CHANGE,
                '[{"changed": {"fields": ["Status", "Assigned to"]}}]',
            ),
            (
                now - datetime.timedelta(hours=4, minutes=5),
                order_ct,
                flagship_order,
                CHANGE,
                '[{"added": {"name": "shipment event", "object": "Label created — Portland, OR"}}]',
            ),
            (
                now - datetime.timedelta(hours=6, minutes=30),
                customer_ct,
                flagship_customer,
                CHANGE,
                '[{"changed": {"fields": ["Tier", "Is verified"]}}]',
            ),
            (
                now - datetime.timedelta(hours=17, minutes=50),
                order_ct,
                flagship_order,
                ADDITION,
                '[{"added": {}}]',
            ),
        ]
        for action_time, ct, obj, flag, msg in recent_specs:
            log_entries.append(
                LogEntry(
                    action_time=action_time,
                    user=admin_user,
                    content_type=ct,
                    object_id=str(obj.pk),
                    object_repr=str(obj)[:200],
                    action_flag=flag,
                    change_message=msg,
                )
            )
        LogEntry.objects.bulk_create(log_entries)

        admin_caching.invalidate()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded Lightning Admin demo: {len(products)} products, "
                f"{len(customers)} customers, {len(orders)} orders, "
                f"{len(tickets)} support tickets. "
                f"Sign in as {admin_user.username!r}."
            )
        )
