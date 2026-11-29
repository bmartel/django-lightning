"""Lightning Admin: the JSON API over the stock ModelAdmin views, and its routing.

The interface is only as correct as these endpoints: they must apply the same
permissions, validation and side effects as ``django.contrib.admin``.
"""

from __future__ import annotations

import datetime
import json

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import resolve, reverse
from django.utils import timezone

from django_lightning.admin_ui.site import _script_safe_json
from tests.sampleapp.models import Category, Label, Product, Ticket

API = "/admin/-/api/"
PASSWORD = "v3ry-Str0ng-Passphrase!"


@pytest.fixture(autouse=True)
def empty_admin_cache():
    """Cached home page data and charts must not leak from one test to the next."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def admin_settings_row(request):
    """The settings record the migration creates.

    Tests elsewhere in the suite that flush the database remove it, so tests
    here that use the database put it back instead of depending on run order.
    """
    if "db" not in request.fixturenames:
        return
    request.getfixturevalue("db")
    from django_lightning.models import AdminSettings

    AdminSettings.objects.get_or_create(pk=AdminSettings.SINGLETON_PK)


@pytest.fixture
def superuser(db):
    return get_user_model().objects.create_superuser("root", "root@example.com", PASSWORD)


@pytest.fixture
def admin(superuser):
    client = Client()
    client.force_login(superuser)
    return client


@pytest.fixture
def staff(db):
    """A staff user who may only view products."""
    user = get_user_model().objects.create_user(
        "viewer", "viewer@example.com", PASSWORD, is_staff=True
    )
    user.user_permissions.add(Permission.objects.get(codename="view_product"))
    client = Client()
    client.force_login(user)
    return client


def make_product(name="Widget", **extra):
    extra.setdefault("price", "9.50")
    extra.setdefault("created_at", timezone.now())
    return Product.objects.create(name=name, **extra)


def fields_of(form):
    """Every described field of a change form, by input name."""
    return {cell["name"]: cell for fs in form["fieldsets"] for line in fs["lines"] for cell in line}


# --------------------------------------------------------------------------- #
# Routing: the shell replaces the pages, the URL names stay
# --------------------------------------------------------------------------- #
def test_url_names_are_unchanged():
    assert reverse("admin:index") == "/admin/"
    assert reverse("admin:sampleapp_product_changelist") == "/admin/sampleapp/product/"
    assert (
        reverse("admin:sampleapp_product_change", args=[5]) == "/admin/sampleapp/product/5/change/"
    )
    assert reverse("admin:app_list", kwargs={"app_label": "sampleapp"}) == "/admin/sampleapp/"
    assert resolve("/admin/sampleapp/product/").url_name == "sampleapp_product_changelist"


@pytest.mark.django_db
def test_anonymous_page_request_redirects_to_login():
    response = Client().get("/admin/sampleapp/product/")
    assert response.status_code == 302
    assert response["Location"] == "/admin/login/?next=/admin/sampleapp/product/"


@pytest.mark.django_db
def test_login_page_is_the_shell_and_carries_no_data_for_anonymous_visitors():
    response = Client().get("/admin/login/")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'id="la-bootstrap"' in html
    assert "lightning_admin/app/main.js" in html
    # No inline script or style: the page must work under `default-src 'self'`.
    assert "<style" not in html
    assert "<script>" not in html
    boot = json.loads(html.split('id="la-bootstrap">', 1)[1].split("</script>", 1)[0])
    assert boot["user"] is None
    assert boot["allowed"] is False
    assert boot["apps"] == []


def test_shell_loads_only_same_origin_assets(admin):
    """Scripts, styles and the typeface all come from this package's static files."""
    html = admin.get("/admin/").content.decode()
    assert "lightning_admin/vendor/fonts/google-sans-flex/latin.woff2" in html
    assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html
    assert "//cdn" not in html
    from django.contrib.staticfiles import finders

    for asset in (
        "lightning_admin/admin.css",
        "lightning_admin/app/main.js",
        "lightning_admin/vendor/alacris/ui/index.js",
        "lightning_admin/vendor/fonts/google-sans-flex/latin.woff2",
        "lightning_admin/vendor/fonts/google-sans-flex/latin-ext.woff2",
        "lightning_admin/vendor/fonts/google-sans-flex/OFL.txt",
    ):
        assert finders.find(asset), asset


def test_shell_pages_are_served_for_standard_admin_urls(admin):
    for path in (
        "/admin/",
        "/admin/sampleapp/",
        "/admin/sampleapp/product/",
        "/admin/sampleapp/product/add/",
        "/admin/sampleapp/product/1/change/",
        "/admin/sampleapp/product/1/delete/",
        "/admin/sampleapp/product/1/history/",
        "/admin/password_change/",
    ):
        response = admin.get(path)
        assert response.status_code == 200, path
        assert b'id="la-bootstrap"' in response.content, path
        assert "no-store" in response["Cache-Control"]


def test_login_page_redirects_signed_in_staff_to_a_safe_next(admin):
    assert admin.get("/admin/login/?next=/admin/sampleapp/product/")["Location"] == (
        "/admin/sampleapp/product/"
    )
    # A target outside the admin is never followed.
    assert admin.get("/admin/login/?next=https://evil.example/")["Location"] == "/admin/"
    assert admin.get("/admin/login/?next=//evil.example/admin/")["Location"] == "/admin/"


def test_opted_out_model_admin_keeps_the_stock_pages(admin):
    Ticket.objects.create(title="Broken")
    response = admin.get("/admin/sampleapp/ticket/")
    assert response.status_code == 200
    assert b'id="la-bootstrap"' not in response.content
    assert b'id="changelist"' in response.content
    assert admin.get(f"{API}m/sampleapp/ticket/").status_code == 404
    session = admin.get(f"{API}session/").json()
    ticket = next(
        m for app in session["apps"] for m in app["models"] if m["model_name"] == "ticket"
    )
    assert ticket["classic"] is True


def test_other_admin_urls_fall_through_to_the_stock_site(admin):
    # The JavaScript catalog is a stock view this interface does not replace.
    response = admin.get("/admin/jsi18n/")
    assert response.status_code == 200
    assert "javascript" in response["Content-Type"]


def test_stock_form_posts_to_a_shell_url_reach_the_stock_view(admin):
    """An action's stock confirmation page posts back to the list URL."""
    product = make_product()
    response = admin.post(
        "/admin/sampleapp/product/",
        {"action": "delete_selected", "_selected_action": [product.pk], "post": "yes"},
    )
    assert response.status_code == 302
    assert not Product.objects.filter(pk=product.pk).exists()


def test_bootstrap_json_cannot_close_its_script_element():
    text = _script_safe_json({"title": "</script><script>alert(1)</script>", "amp": "a&b"})
    assert "<" not in text and ">" not in text and "&" not in text
    assert json.loads(text) == {"title": "</script><script>alert(1)</script>", "amp": "a&b"}


# --------------------------------------------------------------------------- #
# Authentication and authorization
# --------------------------------------------------------------------------- #
@pytest.mark.django_db
def test_api_requires_a_staff_session():
    client = Client()
    for path in ("index/", "search/?q=ab", "m/sampleapp/product/", "m/sampleapp/product/add/"):
        response = client.get(API + path)
        assert response.status_code == 401, path
        assert response.json()["error"] == "auth"


@pytest.mark.django_db
def test_non_staff_users_are_refused():
    user = get_user_model().objects.create_user("plain", "plain@example.com", PASSWORD)
    client = Client()
    client.force_login(user)
    assert client.get(f"{API}m/sampleapp/product/").status_code == 401
    session = client.get(f"{API}session/").json()
    assert session["allowed"] is False
    assert session["apps"] == []


@pytest.mark.django_db
def test_login_and_logout(superuser):
    client = Client(enforce_csrf_checks=True)
    form = client.get(f"{API}login/").json()["form"]
    assert [f["name"] for f in form["fields"]] == ["username", "password"]
    assert form["fields"][1]["type"] == "password"
    token = client.get(f"{API}session/").json()["csrf"]

    bad = client.post(
        f"{API}login/", {"username": "root", "password": "nope"}, headers={"X-CSRFToken": token}
    )
    assert bad.status_code == 422
    assert bad.json()["errors"]["non_field"]

    good = client.post(
        f"{API}login/", {"username": "root", "password": PASSWORD}, headers={"X-CSRFToken": token}
    )
    assert good.status_code == 200
    session = good.json()["session"]
    assert session["allowed"] is True
    assert session["user"]["username"] == "root"
    assert {app["app_label"] for app in session["apps"]} >= {"sampleapp", "auth"}

    out = client.post(f"{API}logout/", headers={"X-CSRFToken": session["csrf"]})
    assert out.json()["session"]["user"] is None
    assert client.get(f"{API}index/").status_code == 401


@pytest.mark.django_db
def test_login_refuses_non_staff_accounts():
    get_user_model().objects.create_user("plain", "plain@example.com", PASSWORD)
    response = Client().post(f"{API}login/", {"username": "plain", "password": PASSWORD})
    assert response.status_code == 422


def test_state_changing_requests_need_the_csrf_token(superuser):
    client = Client(enforce_csrf_checks=True)
    client.force_login(superuser)
    product = make_product()
    response = client.post(f"{API}m/sampleapp/product/{product.pk}/delete/", {"post": "yes"})
    assert response.status_code == 403
    assert Product.objects.filter(pk=product.pk).exists()


def test_model_permissions_are_the_model_admins(staff):
    product = make_product()
    listing = staff.get(f"{API}m/sampleapp/product/").json()
    assert listing["perms"] == {"add": False, "change": False, "delete": False}
    # Only the action a viewer is allowed (`permissions=["view"]`) is offered.
    assert [a["name"] for a in listing["actions"]] == ["export_names"]
    refused = staff.post(
        f"{API}m/sampleapp/product/",
        {
            "action": "make_live",
            "index": "0",
            "select_across": "0",
            "_selected_action": [product.pk],
        },
    )
    product.refresh_from_db()
    assert product.status == "draft", refused.content
    # May view: the form is entirely read-only and offers no save.
    form = staff.get(f"{API}m/sampleapp/product/{product.pk}/change/").json()
    assert all(cell.get("readonly") for cell in fields_of(form).values())
    assert not any(form["buttons"].values())
    # May not add, change, delete, or see another model.
    assert staff.get(f"{API}m/sampleapp/product/add/").status_code == 403
    assert (
        staff.post(f"{API}m/sampleapp/product/{product.pk}/delete/", {"post": "yes"}).status_code
        == 403
    )
    assert (
        staff.post(
            f"{API}m/sampleapp/product/{product.pk}/change/", {"name": "Hacked", "_save": "1"}
        ).status_code
        == 403
    )
    assert staff.get(f"{API}m/sampleapp/category/").status_code == 403
    product.refresh_from_db()
    assert product.name == "Widget"
    apps = staff.get(f"{API}session/").json()["apps"]
    assert [m["model_name"] for app in apps for m in app["models"]] == ["product"]


def test_unknown_models_and_objects_are_404(admin):
    assert admin.get(f"{API}m/sampleapp/nothing/").status_code == 404
    assert admin.get(f"{API}m/sampleapp/product/999/change/").status_code == 404
    assert admin.get(f"{API}m/sampleapp/product/999/delete/").status_code == 404
    assert admin.get(f"{API}m/sampleapp/product/999/history/").status_code == 404


# --------------------------------------------------------------------------- #
# Changelist
# --------------------------------------------------------------------------- #
def test_changelist_columns_rows_and_typed_cells(admin):
    category = Category.objects.create(name="Tools")
    product = make_product(category=category, status="live", quantity=3)
    data = admin.get(f"{API}m/sampleapp/product/").json()

    labels = [c["label"] for c in data["columns"]]
    assert labels == ["name", "category", "status", "price", "quantity", "is active", "Badge"]
    assert data["columns"][0]["link"] is True
    assert data["columns"][0]["sortable"] is True
    assert data["columns"][-1]["sortable"] is False

    (row,) = data["rows"]
    cells = dict(zip(labels, row["cells"].values(), strict=True))
    assert row["pk"] == str(product.pk)
    assert row["url"] == f"/admin/sampleapp/product/{product.pk}/change/"
    assert cells["name"] == "Widget"
    assert cells["category"] == str(category)
    assert cells["status"] == "Live"
    assert cells["is active"] == {"bool": True}
    # `format_html` output is marked as markup; nothing else is.
    assert cells["Badge"] == {"html": "<b>LIVE</b>"}
    # list_editable: the cell is a described form field.
    assert cells["quantity"]["field"]["name"] == "form-0-quantity"
    assert cells["quantity"]["field"]["value"] == "3"
    assert data["count"] == 1
    assert data["search"]["enabled"] is True
    assert [a["name"] for a in data["actions"]] == ["delete_selected", "make_live", "export_names"]


def test_plain_text_cells_are_never_marked_as_markup(admin):
    make_product(name="<img src=x onerror=alert(1)>")
    row = admin.get(f"{API}m/sampleapp/product/").json()["rows"][0]
    name = next(iter(row["cells"].values()))
    assert name == "<img src=x onerror=alert(1)>"  # a string: rendered as text


def test_changelist_search_filter_sort_and_paging_use_the_stock_parameters(admin):
    tools = Category.objects.create(name="Tools")
    for i in range(5):
        make_product(name=f"Bolt {i}", status="live" if i % 2 else "draft", category=tools)
    make_product(name="Hammer", status="live")

    assert admin.get(f"{API}m/sampleapp/product/?q=bolt").json()["count"] == 5
    live = admin.get(f"{API}m/sampleapp/product/?status__exact=live").json()
    assert live["count"] == 3
    assert live["full_count"] == 6
    assert live["has_active_filters"] is True
    status = next(f for f in live["filters"] if f["title"] == "status")
    assert [c["label"] for c in status["choices"]] == ["All", "Draft", "Live"]
    assert status["choices"][2]["selected"] is True
    assert status["choices"][1]["query"] == "?status__exact=draft"

    index = next(c["index"] for c in live["columns"] if c["label"] == "name")
    ordered = admin.get(f"{API}m/sampleapp/product/?o=-{index}").json()
    names = [next(iter(r["cells"].values())) for r in ordered["rows"]]
    assert names == sorted(names, reverse=True)
    assert ordered["columns"][0]["sorted"] is True
    assert ordered["columns"][0]["ascending"] is False

    assert admin.get(f"{API}m/sampleapp/product/?nope=1").status_code == 400


def test_changelist_links_keep_the_active_filters(admin):
    product = make_product(status="live")
    row = admin.get(f"{API}m/sampleapp/product/?status__exact=live").json()["rows"][0]
    assert row["url"] == (
        f"/admin/sampleapp/product/{product.pk}/change/?_changelist_filters=status__exact%3Dlive"
    )
    saved = admin.post(
        f"{API}m/sampleapp/product/{product.pk}/change/?_changelist_filters=status__exact%3Dlive",
        product_post(product, name="Renamed"),
    ).json()
    assert saved["redirect"] == "/admin/sampleapp/product/?status__exact=live"


def test_date_hierarchy_is_described(admin):
    make_product(created_at=datetime.datetime(2024, 3, 5, 12, 0, tzinfo=datetime.UTC))
    make_product(created_at=datetime.datetime(2025, 7, 9, 12, 0, tzinfo=datetime.UTC))
    hierarchy = admin.get(f"{API}m/sampleapp/product/").json()["date_hierarchy"]
    assert [c["label"] for c in hierarchy["choices"]] == ["2024", "2025"]
    assert hierarchy["choices"][0]["query"] == "?created_at__year=2024"


def test_list_editable_saves_and_reports_errors(admin):
    product = make_product(quantity=1)
    body = {
        "form-TOTAL_FORMS": "1",
        "form-INITIAL_FORMS": "1",
        "form-MIN_NUM_FORMS": "0",
        "form-MAX_NUM_FORMS": "1000",
        "form-0-id": str(product.pk),
        "form-0-quantity": "42",
        "_save": "1",
    }
    ok = admin.post(f"{API}m/sampleapp/product/", body)
    assert ok.status_code == 200
    assert ok.json()["ok"] is True
    product.refresh_from_db()
    assert product.quantity == 42

    bad = admin.post(f"{API}m/sampleapp/product/", {**body, "form-0-quantity": "many"})
    assert bad.status_code == 422
    assert "form-0-quantity" in bad.json()["errors"]["fields"]


# --------------------------------------------------------------------------- #
# Actions
# --------------------------------------------------------------------------- #
def test_custom_action_runs_and_reports_its_message(admin):
    a, b = make_product("A"), make_product("B")
    response = admin.post(
        f"{API}m/sampleapp/product/",
        {"action": "make_live", "index": "0", "select_across": "0", "_selected_action": [a.pk]},
    )
    body = response.json()
    assert body["ok"] is True
    assert body["messages"] == [{"level": "info", "text": "1 product(s) marked live."}]
    a.refresh_from_db()
    b.refresh_from_db()
    assert (a.status, b.status) == ("live", "draft")


def test_delete_selected_asks_first_then_deletes(admin):
    category = Category.objects.create(name="Tools")
    make_product("Keep")
    Category.objects.create(name="Other")
    doomed = make_product("Doomed", category=category)
    select = {
        "action": "delete_selected",
        "index": "0",
        "select_across": "0",
        "_selected_action": [doomed.pk],
    }
    confirm = admin.post(f"{API}m/sampleapp/product/", select).json()["confirm"]
    assert confirm["model_count"] == [["products", 1]]
    # One list per selected object, each naming the object and what goes with it.
    assert confirm["objects"][0][0]["html"].startswith("Product: <a href=")
    assert Product.objects.filter(pk=doomed.pk).exists()

    done = admin.post(f"{API}m/sampleapp/product/", {**select, "post": "yes"}).json()
    assert done["ok"] is True
    assert list(Product.objects.values_list("name", flat=True)) == ["Keep"]
    assert LogEntry.objects.filter(object_id=str(doomed.pk)).exists()


def test_action_returning_a_file_is_passed_through(admin):
    make_product("Zed")
    make_product("Abe")
    response = admin.post(
        f"{API}m/sampleapp/product/",
        {"action": "export_names", "index": "0", "select_across": "1", "_selected_action": ["1"]},
    )
    assert response["X-Lightning-Passthrough"] == "1"
    assert "attachment" in response["Content-Disposition"]
    assert response.content == b"Abe\nZed"


def test_action_without_a_selection_reports_the_admins_warning(admin):
    make_product()
    body = admin.post(
        f"{API}m/sampleapp/product/", {"action": "make_live", "index": "0", "select_across": "0"}
    ).json()
    assert body["messages"][0]["level"] == "warning"


# --------------------------------------------------------------------------- #
# Change form
# --------------------------------------------------------------------------- #
def product_post(product=None, **overrides):
    """A complete, valid product form (the test model has few optional fields)."""
    category, _ = Category.objects.get_or_create(name="Default")
    body = {
        "name": "Widget",
        "status": "draft",
        "is_active": "on",
        "category": str(category.pk),
        "description": "",
        "price": "9.50",
        "weight": "1",
        "quantity": "0",
        "released_on": "2025-01-01",
        "available_from": "08:00:00",
        "created_at_0": "2025-01-02",
        "created_at_1": "03:04:05",
        "attributes": '{"k": 1}',
        "origin_ip": "127.0.0.1",
        "_save": "1",
    }
    body.update(overrides)
    return body


def test_add_form_describes_fieldsets_and_widgets(admin):
    form = admin.get(f"{API}m/sampleapp/product/add/").json()
    assert form["add"] is True
    assert [fs["name"] for fs in form["fieldsets"]] == ["", "Stock", "Details"]
    assert form["fieldsets"][2]["collapsed"] is True
    assert form["fieldsets"][2]["description"] == "Scheduling and metadata"
    # Two fields declared on one line stay on one line.
    assert [c["name"] for c in form["fieldsets"][0]["lines"][1]] == ["status", "is_active"]

    cells = fields_of(form)
    assert "thumbnail" not in cells and "api_token" not in cells  # ModelAdmin.exclude
    assert cells["name"]["widget"] == "input" and cells["name"]["required"] is True
    assert cells["status"]["widget"] == "select"
    assert {"value": "live", "label": "Live"} in cells["status"]["choices"]
    assert cells["is_active"] == {**cells["is_active"], "widget": "checkbox", "value": True}
    assert cells["description"]["widget"] == "textarea"
    assert cells["price"]["type"] == "number"
    assert cells["released_on"]["widget"] == "date"
    assert cells["available_from"]["widget"] == "time"
    assert cells["created_at"]["widget"] == "datetime" and cells["created_at"]["split"] is True
    assert cells["attributes"]["widget"] == "textarea" and cells["attributes"]["code"] is True
    assert cells["category"]["widget"] == "lookup"
    assert cells["category"]["autocomplete"] == {
        "app_label": "sampleapp",
        "model_name": "product",
        "field_name": "category",
    }
    assert cells["public_id"]["readonly"] is True
    assert form["buttons"] == {
        "save": True,
        "save_continue": True,
        "save_add_another": True,
        "save_as_new": False,
        "delete": False,
    }


def test_add_validates_with_the_model_form_then_saves_and_logs(admin):
    invalid = admin.post(
        f"{API}m/sampleapp/product/add/", product_post(name="", price="abc", attributes="{")
    )
    assert invalid.status_code == 422
    errors = invalid.json()["errors"]["fields"]
    assert set(errors) == {"name", "price", "attributes"}
    assert errors["name"] == ["This field is required."]
    assert Product.objects.count() == 0

    created = admin.post(f"{API}m/sampleapp/product/add/", product_post(name="Gadget"))
    assert created.status_code == 200
    body = created.json()
    assert body["redirect"] == "/admin/sampleapp/product/"
    product = Product.objects.get()
    # The admin's message links the object; it arrives as plain text.
    assert body["messages"] == [
        {"level": "success", "text": f"The product “{product}” was added successfully."}
    ]
    assert product.name == "Gadget"
    assert timezone.localtime(product.created_at).strftime("%Y-%m-%d %H:%M:%S") == (
        "2025-01-02 03:04:05"
    )
    entry = LogEntry.objects.get()
    assert entry.object_id == str(product.pk)
    assert entry.is_addition()


def test_save_buttons_redirect_like_the_stock_admin(admin):
    product = make_product()
    base = f"{API}m/sampleapp/product/{product.pk}/change/"
    body = product_post(product)
    del body["_save"]
    assert admin.post(base, {**body, "_continue": "1"}).json()["redirect"] == (
        f"/admin/sampleapp/product/{product.pk}/change/"
    )
    assert admin.post(base, {**body, "_addanother": "1"}).json()["redirect"] == (
        "/admin/sampleapp/product/add/"
    )


def test_change_form_values_round_trip_without_losing_seconds(admin):
    when = datetime.datetime(2025, 5, 6, 7, 8, 9, tzinfo=datetime.UTC)
    product = make_product(
        created_at=when,
        released_on=datetime.date(2025, 5, 1),
        available_from=datetime.time(9, 30, 15),
        attributes={"a": 1},
        weight=1.5,
    )
    form = admin.get(f"{API}m/sampleapp/product/{product.pk}/change/").json()
    cells = fields_of(form)
    assert cells["created_at"]["value"] == ["2025-05-06", "07:08:09"]
    assert cells["released_on"]["value"] == "2025-05-01"
    assert cells["available_from"]["value"] == "09:30:15"
    assert json.loads(cells["attributes"]["value"]) == {"a": 1}
    assert form["object"] == str(product)
    assert form["history_url"] == f"/admin/sampleapp/product/{product.pk}/history/"
    assert form["buttons"]["delete"] is True

    post = product_post(
        product,
        name="Renamed",
        created_at_0=cells["created_at"]["value"][0],
        created_at_1=cells["created_at"]["value"][1],
        released_on=cells["released_on"]["value"],
        available_from=cells["available_from"]["value"],
        attributes=cells["attributes"]["value"],
        weight="1.5",
    )
    assert admin.post(f"{API}m/sampleapp/product/{product.pk}/change/", post).json()["ok"] is True
    product.refresh_from_db()
    assert product.name == "Renamed"
    assert product.created_at == when
    assert product.available_from == datetime.time(9, 30, 15)
    assert LogEntry.objects.get().is_change()


def test_inline_formset_is_described_and_saved(admin):
    form = admin.get(f"{API}m/sampleapp/category/add/").json()
    (inline,) = form["inlines"]
    assert inline["prefix"] == "products"
    assert inline["layout"] == "table"
    assert len(inline["forms"]) == 1  # extra = 1
    assert inline["template"]["prefix"] == "products-__prefix__"
    assert [f["name"] for f in inline["template"]["fields"]] == [
        "products-__prefix__-name",
        "products-__prefix__-status",
        "products-__prefix__-price",
        "products-__prefix__-created_at",
    ]
    management = {h["name"]: h["value"] for h in inline["management"]}
    assert management["products-TOTAL_FORMS"] == "1"

    response = admin.post(
        f"{API}m/sampleapp/category/add/",
        {
            "name": "Tools",
            "products-TOTAL_FORMS": "2",
            "products-INITIAL_FORMS": "0",
            "products-MIN_NUM_FORMS": "0",
            "products-MAX_NUM_FORMS": "1000",
            "products-0-name": "Hammer",
            "products-0-status": "live",
            "products-0-price": "12.00",
            "products-0-created_at_0": "2025-01-01",
            "products-0-created_at_1": "10:00:00",
            "products-1-name": "",
            "products-1-status": "draft",
            "products-1-price": "abc",
            "products-1-created_at_0": "",
            "products-1-created_at_1": "",
            "_save": "1",
        },
    )
    assert response.status_code == 422
    errors = response.json()["errors"]["fields"]
    assert "products-1-price" in errors and "products-0-name" not in errors
    assert Category.objects.count() == 0


def test_inline_rows_are_created_changed_and_deleted(admin):
    category = Category.objects.create(name="Tools")
    keep = make_product("Keep", category=category)
    drop = make_product("Drop", category=category)
    form = admin.get(f"{API}m/sampleapp/category/{category.pk}/change/").json()
    (inline,) = form["inlines"]
    existing = [f for f in inline["forms"] if f["original"]]
    assert len(existing) == 2
    assert all(f["delete_name"] for f in existing)
    hidden = {h["name"]: h["value"] for f in existing for h in f["hidden"]}

    body = {
        "name": "Tools",
        "products-TOTAL_FORMS": "3",
        "products-INITIAL_FORMS": "2",
        "products-MIN_NUM_FORMS": "0",
        "products-MAX_NUM_FORMS": "1000",
        "products-2-name": "New",
        "products-2-status": "draft",
        "products-2-price": "1.00",
        "products-2-created_at_0": "2025-01-01",
        "products-2-created_at_1": "10:00:00",
        "_save": "1",
        **hidden,
    }
    for i, product in enumerate(Product.objects.filter(category=category).order_by("pk")):
        body.update(
            {
                f"products-{i}-name": "Kept!" if product.pk == keep.pk else product.name,
                f"products-{i}-status": "draft",
                f"products-{i}-price": "9.50",
                f"products-{i}-created_at_0": "2025-01-01",
                f"products-{i}-created_at_1": "10:00:00",
            }
        )
        if product.pk == drop.pk:
            body[f"products-{i}-DELETE"] = "on"
    assert admin.post(f"{API}m/sampleapp/category/{category.pk}/change/", body).json()["ok"]
    assert sorted(category.products.values_list("name", flat=True)) == ["Kept!", "New"]


def test_large_relations_are_looked_up_instead_of_listed(admin, settings):
    settings.LIGHTNING = {**settings.LIGHTNING, "ADMIN_MAX_CHOICES": 3}
    get_user_model().objects.bulk_create(
        get_user_model()(username=f"u{i}", email=f"u{i}@example.com") for i in range(5)
    )
    form = admin.get(f"{API}m/app/tenant/add/").json()
    user_field = form["inlines"][0]["template"]["fields"][0]
    assert user_field["widget"] == "lookup"
    assert user_field["choices"] == []


def test_user_form_never_exposes_the_password_hash(admin, superuser):
    raw = admin.get(f"{API}m/app/user/{superuser.pk}/change/").content.decode()
    assert superuser.password not in raw
    password = fields_of(json.loads(raw))["password"]
    assert password["widget"] == "password-hash"
    assert password["value"] is None
    assert {row["label"] for row in password["summary"]} >= {"algorithm"}
    assert all(superuser.password.split("$")[-1] not in row["value"] for row in password["summary"])


def test_admin_can_set_another_users_password(admin):
    user = get_user_model().objects.create_user("sam", "sam@example.com", PASSWORD)
    path = f"{API}m/app/user/{user.pk}/password/"
    form = admin.get(path).json()
    assert {"password1", "password2"} <= set(fields_of(form))
    mismatch = admin.post(path, {"password1": "a-New-passphrase-9", "password2": "different"})
    assert mismatch.status_code == 422
    done = admin.post(
        path,
        {
            "usable_password": "true",
            "password1": "a-New-passphrase-9",
            "password2": "a-New-passphrase-9",
        },
    )
    assert done.json()["ok"] is True
    user.refresh_from_db()
    assert user.check_password("a-New-passphrase-9")


def test_own_password_change(admin, superuser):
    form = admin.get(f"{API}password-change/").json()["form"]
    assert [f["name"] for f in form["fields"]] == ["old_password", "new_password1", "new_password2"]
    wrong = admin.post(
        f"{API}password-change/",
        {
            "old_password": "nope",
            "new_password1": "x-New-pass-123!",
            "new_password2": "x-New-pass-123!",
        },
    )
    assert wrong.status_code == 422
    assert "old_password" in wrong.json()["errors"]["fields"]
    done = admin.post(
        f"{API}password-change/",
        {
            "old_password": PASSWORD,
            "new_password1": "x-New-pass-123!",
            "new_password2": "x-New-pass-123!",
        },
    )
    assert done.json()["ok"] is True
    superuser.refresh_from_db()
    assert superuser.check_password("x-New-pass-123!")
    # The session survives its own password change.
    assert admin.get(f"{API}index/").status_code == 200


# --------------------------------------------------------------------------- #
# Delete, history, overview, search
# --------------------------------------------------------------------------- #
def test_delete_confirms_with_related_objects_then_deletes(admin):
    category = Category.objects.create(name="Tools")
    make_product("Hammer", category=category)
    info = admin.get(f"{API}m/sampleapp/category/{category.pk}/delete/").json()
    assert info["object"] == str(category)
    assert info["model_count"] == [["categorys", 1]]
    assert info["perms_lacking"] == [] and info["protected"] == []
    done = admin.post(f"{API}m/sampleapp/category/{category.pk}/delete/", {"post": "yes"}).json()
    assert done == {**done, "ok": True, "redirect": "/admin/sampleapp/category/"}
    assert not Category.objects.exists()
    assert Product.objects.get().category is None  # SET_NULL, as the model says


def test_history_and_recent_actions(admin):
    admin.post(f"{API}m/sampleapp/label/add/", {"code": "blue", "text": "Blue", "_save": "1"})
    admin.post(
        f"{API}m/sampleapp/label/blue/change/", {"code": "blue", "text": "Azure", "_save": "1"}
    )
    assert Label.objects.get().text == "Azure"
    history = admin.get(f"{API}m/sampleapp/label/blue/history/").json()
    assert [e["action"] for e in history["entries"]] == ["add", "change"]
    assert history["entries"][1]["message"] == "Changed Text."
    recent = admin.get(f"{API}index/").json()["recent"]
    assert [e["action"] for e in recent] == ["change", "add"]
    assert recent[0]["url"] == "/admin/sampleapp/label/blue/change/"


def test_global_search_covers_searchable_models_the_user_may_see(admin, staff):
    Category.objects.create(name="Blue things")
    Label.objects.create(code="blue", text="Blue")
    make_product("Blue widget")
    groups = {g["name"]: g for g in admin.get(f"{API}search/?q=blue").json()["groups"]}
    assert set(groups) == {"Categorys", "Products", "Labels"}
    assert groups["Labels"]["results"] == [
        {"label": str(Label.objects.get()), "url": "/admin/sampleapp/label/blue/change/"}
    ]
    assert admin.get(f"{API}search/?q=b").json()["groups"] == []
    # A user who may only view products never sees the others.
    limited = staff.get(f"{API}search/?q=blue").json()["groups"]
    assert [g["name"] for g in limited] == ["Products"]


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def charts_of(client, query=""):
    body = client.get(f"{API}m/sampleapp/product/charts/{query}").json()
    return {chart["title"]: chart for chart in body["charts"]}


def test_changelist_reports_how_many_charts_a_model_has(admin):
    assert admin.get(f"{API}m/sampleapp/product/").json()["charts"] == 5
    assert admin.get(f"{API}m/sampleapp/label/").json()["charts"] == 0


def test_time_series_buckets_are_complete_and_end_today(admin):
    today = timezone.localdate()
    this_month = timezone.now().replace(day=10, hour=12)
    last_month = (this_month.replace(day=1) - datetime.timedelta(days=5)).replace(day=10)
    make_product("A", created_at=this_month, quantity=4)
    make_product("B", created_at=this_month, quantity=6)
    make_product("C", created_at=last_month, quantity=1)

    charts = charts_of(admin)
    added = charts["Products added"]
    assert added["kind"] == "line" and added["x"] == "time" and added["period"] == "month"
    assert len(added["labels"]) == 12
    assert added["labels"][-1] == today.replace(day=1).isoformat()
    assert added["series"][0]["data"][-2:] == [1, 2]
    assert sum(added["series"][0]["data"]) == 3 and added["total"] == 3
    # An aggregate other than a count is charted the same way.
    stock = charts["Units added"]
    assert stock["kind"] == "column"
    assert stock["series"][0]["data"][-2:] == [1, 10]


def test_time_series_window_follows_old_data(admin):
    """Rows older than the default window move the window to where the data is."""
    make_product("Old", created_at=datetime.datetime(2019, 6, 15, 12, tzinfo=datetime.UTC))
    added = charts_of(admin)["Products added"]
    assert added["labels"][-1] == "2019-06-01"
    assert added["series"][0]["data"][-1] == 1


def test_breakdown_labels_choices_and_relations_and_folds_the_tail(admin):
    categories = [
        Category.objects.create(name=name) for name in ("Tools", "Paint", "Garden", "Lighting")
    ]
    for index, category in enumerate(categories):
        for n in range(4 - index):
            make_product(f"{category.name} {n}", category=category, status="live" if n else "draft")

    charts = charts_of(admin)
    status = charts["Products by status"]
    assert status["kind"] == "bar"
    assert dict(zip(status["labels"], status["series"][0]["data"], strict=True)) == {
        "Live": 6,
        "Draft": 4,
    }
    by_category = charts["Products by category"]  # limit=3: the fourth is folded
    assert by_category["labels"] == [str(c) for c in categories[:3]] + ["Other"]
    assert by_category["series"][0]["data"] == [4, 3, 2, 1]


def test_charts_follow_the_list_filters_and_search(admin):
    make_product("Bolt", status="live")
    make_product("Nut", status="live")
    make_product("Bolt cutter", status="draft")
    live = charts_of(admin, "?status__exact=live")["Products by status"]
    assert live["labels"] == ["Live"] and live["series"][0]["data"] == [2]
    found = charts_of(admin, "?q=bolt")["Products added"]
    assert found["total"] == 2
    assert admin.get(f"{API}m/sampleapp/product/charts/?nope=1").status_code == 400


def test_raw_echarts_option_is_passed_through(admin):
    make_product("A", quantity=40)
    gauge = charts_of(admin)["Stock gauge"]
    assert gauge["option"]["series"][0]["type"] == "gauge"
    assert gauge["option"]["series"][0]["data"][0]["value"] == 40


def test_charts_need_the_models_view_permission(staff):
    assert staff.get(f"{API}m/sampleapp/product/charts/").status_code == 200
    assert staff.get(f"{API}m/sampleapp/category/charts/").status_code == 403
    assert Client().get(f"{API}m/sampleapp/product/charts/").status_code == 401


def test_charts_are_derived_from_date_hierarchy_and_list_filter(admin, monkeypatch):
    from django.contrib import admin as django_admin

    from django_lightning.admin_ui import charts as chart_module

    model_admin = django_admin.site._registry[Product]
    monkeypatch.setattr(type(model_admin), "lightning_charts", None)
    make_product("A", status="live")
    found = charts_of(admin)
    assert list(found) == ["Products by created at", "Products by status", "Products by is active"]
    assert found["Products by is active"]["labels"] == ["Yes"]
    # An empty declaration switches charts off.
    monkeypatch.setattr(type(model_admin), "lightning_charts", ())
    assert chart_module.charts_for(model_admin, None) == []
    assert admin.get(f"{API}m/sampleapp/product/").json()["charts"] == 0


def test_dashboard_counts_pinned_charts_and_activity(admin, staff):
    make_product("A")
    make_product("B")
    Category.objects.create(name="Tools")
    admin.post(f"{API}m/sampleapp/label/add/", {"code": "blue", "text": "Blue", "_save": "1"})

    home = admin.get(f"{API}index/").json()
    assert home["counts"]["sampleapp/product"] == 2
    assert home["counts"]["sampleapp/category"] == 1
    assert "sampleapp/ticket" not in home["counts"]  # keeps the stock pages
    pinned = {chart["title"]: chart for chart in home["charts"]}
    assert pinned["Products added"]["url"] == "/admin/sampleapp/product/"
    assert "Products by status" not in pinned  # not declared with dashboard=True
    activity = home["activity"]
    assert activity["scope"] == "all" and activity["stacked"] is True
    assert [s["name"] for s in activity["series"]] == ["Addition", "Change", "Deletion"]
    assert len(activity["labels"]) == 30 and activity["series"][0]["data"][-1] == 1
    assert [entry["object"] for entry in home["recent"]] == ["Label object (blue)"]

    # A user who may only view products sees only that, and only their own activity.
    limited = staff.get(f"{API}index/").json()
    assert limited["counts"] == {"sampleapp/product": 2}
    assert [chart["title"] for chart in limited["charts"]] == ["Products added"]
    assert limited["activity"]["scope"] == "own" and limited["activity"]["total"] == 0


def test_dashboard_skips_counts_for_tables_marked_too_large(admin, monkeypatch):
    from django.contrib import admin as django_admin

    monkeypatch.setattr(type(django_admin.site._registry[Product]), "show_full_result_count", False)
    make_product("A")
    counts = admin.get(f"{API}index/").json()["counts"]
    assert "sampleapp/product" not in counts and "sampleapp/category" in counts


def test_system_check_reports_bad_chart_declarations(monkeypatch):
    from django.contrib import admin as django_admin

    from django_lightning.admin_ui import charts as chart_module
    from django_lightning.checks import check_admin_charts

    assert check_admin_charts(None) == []
    monkeypatch.setattr(
        type(django_admin.site._registry[Product]),
        "lightning_charts",
        (chart_module.TimeSeries("name"), chart_module.Breakdown("missing"), "status"),
    )
    assert sorted(issue.id for issue in check_admin_charts(None)) == [
        "django_lightning.E010",
        "django_lightning.E011",
        "django_lightning.E011",
    ]


# --------------------------------------------------------------------------- #
# Caching, configured from the admin
# --------------------------------------------------------------------------- #
SETTINGS = f"{API}m/django_lightning/adminsettings/1/change/"


def test_home_page_is_cached_per_user_and_cleared_by_admin_writes(admin, staff):
    make_product("A")
    first = admin.get(f"{API}index/").json()
    assert first["counts"]["sampleapp/product"] == 1
    assert first["cache"] == {**first["cache"], "seconds": 60, "hit": False}

    # A row written outside the admin does not show until the entry expires...
    make_product("B")
    second = admin.get(f"{API}index/").json()
    assert second["counts"]["sampleapp/product"] == 1
    assert second["cache"]["hit"] is True and second["cache"]["at"] == first["cache"]["at"]
    # ...or the user asks for fresh numbers...
    assert admin.get(f"{API}index/?refresh=1").json()["counts"]["sampleapp/product"] == 2
    assert admin.get(f"{API}index/").json()["counts"]["sampleapp/product"] == 2

    # ...and anything saved through the admin clears the cache at once.
    assert admin.post(f"{API}m/sampleapp/product/add/", product_post(name="C")).json()["ok"]
    after = admin.get(f"{API}index/").json()
    assert after["counts"]["sampleapp/product"] == 3 and after["cache"]["hit"] is False

    # One user's cached numbers are never served to another.
    limited = staff.get(f"{API}index/").json()
    assert limited["counts"] == {"sampleapp/product": 3}
    assert limited["cache"]["hit"] is False


def test_recent_actions_are_never_cached(admin):
    admin.get(f"{API}index/")
    Label.objects.create(code="x", text="X")
    admin.post(f"{API}m/sampleapp/label/x/change/", {"code": "x", "text": "Y", "_save": "1"})
    assert [e["action"] for e in admin.get(f"{API}index/").json()["recent"]] == ["change"]


def test_insights_are_cached_per_filter_and_cleared_by_actions(admin):
    make_product("A", status="live")
    first = admin.get(f"{API}m/sampleapp/product/charts/?status__exact=live").json()
    make_product("B", status="live")
    cached = admin.get(f"{API}m/sampleapp/product/charts/?status__exact=live&p=1&o=1").json()
    assert cached["cache"]["hit"] is True  # paging and sorting share the entry
    assert cached["charts"] == first["charts"]
    other = admin.get(f"{API}m/sampleapp/product/charts/?status__exact=draft").json()
    assert other["cache"]["hit"] is False  # another filter is another entry

    product = Product.objects.get(name="A")
    admin.post(
        f"{API}m/sampleapp/product/",
        {
            "action": "make_live",
            "index": "0",
            "select_across": "0",
            "_selected_action": [product.pk],
        },
    )
    fresh = admin.get(f"{API}m/sampleapp/product/charts/?status__exact=live").json()
    assert fresh["cache"]["hit"] is False
    assert fresh["charts"][1]["series"][0]["data"] == [2]


def test_cache_durations_are_edited_in_the_admin(admin):
    from django_lightning.models import AdminSettings

    form = admin.get(SETTINGS).json()
    cells = fields_of(form)
    assert cells["dashboard_cache_seconds"]["value"] == "60"
    assert cells["charts_cache_seconds"]["value"] == "60"
    assert form["fieldsets"][0]["name"] == "Caching"
    assert form["list_url"] == "/admin/"  # a single record: "back" goes home
    assert form["buttons"] == {**form["buttons"], "save": True, "save_continue": False}
    assert form["buttons"]["delete"] is False and form["buttons"]["save_add_another"] is False
    assert cells["dashboard_cache_seconds"]["widget"] == "select"
    assert {"value": "300", "label": "5 minutes"} in cells["dashboard_cache_seconds"]["choices"]
    assert {"value": "0", "label": "Off"} in cells["dashboard_cache_seconds"]["choices"]

    not_offered = admin.post(
        SETTINGS, {"dashboard_cache_seconds": "999999", "charts_cache_seconds": "60", "_save": "1"}
    )
    assert not_offered.status_code == 422
    assert "dashboard_cache_seconds" in not_offered.json()["errors"]["fields"]

    make_product("A")
    assert admin.get(f"{API}index/").json()["cache"]["seconds"] == 60
    saved = admin.post(
        SETTINGS, {"dashboard_cache_seconds": "0", "charts_cache_seconds": "300", "_save": "1"}
    ).json()
    assert saved["ok"] is True
    assert saved["redirect"] == "/admin/django_lightning/adminsettings/1/change/"
    assert AdminSettings.load().charts_cache_seconds == 300
    assert LogEntry.objects.filter(object_id="1", content_type__model="adminsettings").exists()

    # With the home page cache off, every visit is computed.
    make_product("B")
    home = admin.get(f"{API}index/").json()
    assert home["counts"]["sampleapp/product"] == 2 and home["cache"]["seconds"] == 0
    assert admin.get(f"{API}m/sampleapp/product/charts/").json()["cache"]["seconds"] == 300


def test_admin_settings_is_a_single_record_only_its_editors_may_change(admin, staff):
    from django_lightning.models import AdminSettings

    assert AdminSettings.objects.count() == 1  # created by the migration
    session = admin.get(f"{API}session/").json()
    entry = next(
        m for app in session["apps"] for m in app["models"] if m["model_name"] == "adminsettings"
    )
    assert entry["single"] is True and entry["add_url"] is None
    assert entry["url"] == "/admin/django_lightning/adminsettings/1/change/"
    assert "django_lightning/adminsettings" not in admin.get(f"{API}index/").json()["counts"]
    assert admin.get(f"{API}m/django_lightning/adminsettings/add/").status_code == 403
    assert (
        admin.post(f"{API}m/django_lightning/adminsettings/1/delete/", {"post": "yes"}).status_code
        == 403
    )
    # Staff without the permission can neither see nor change it.
    assert staff.get(SETTINGS).status_code == 403
    refused = staff.post(
        SETTINGS, {"dashboard_cache_seconds": "0", "charts_cache_seconds": "0", "_save": "1"}
    )
    assert refused.status_code == 403
    assert AdminSettings.load().dashboard_cache_seconds == 60


def test_missing_settings_row_and_cache_outage_fall_back_safely(admin, monkeypatch):
    from django_lightning.admin_ui import caching
    from django_lightning.models import AdminSettings

    AdminSettings.objects.all().delete()
    assert AdminSettings.load().dashboard_cache_seconds == 60

    def broken():
        raise RuntimeError("cache is down")

    monkeypatch.setattr(caching, "backend", broken)
    make_product("A")
    home = admin.get(f"{API}index/").json()
    assert home["counts"]["sampleapp/product"] == 1 and home["cache"]["seconds"] == 0
    caching.invalidate()  # must not raise
