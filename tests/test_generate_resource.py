"""`manage.py generate_resource`: the generated API must actually work and be closed by default."""

import importlib.util
import sys
import types
from decimal import Decimal

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django_bolt import BoltAPI
from django_bolt.testing import TestClient

from app.auth import create_token
from tests.sampleapp.models import Category, Product

pytestmark = pytest.mark.django_db(transaction=True)


def _load(module_name: str, path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def generated(tmp_path, monkeypatch):
    """Generate the Product API into a temp dir and import it as part of the sample app."""
    config = apps.get_app_config("sampleapp")
    monkeypatch.setattr(config, "path", str(tmp_path))
    call_command("generate_resource", "sampleapp.Product")

    created = []
    for package in ("schemas", "routes"):
        name = f"tests.sampleapp.{package}"
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
        created.append(f"{name}.product")
    _load("tests.sampleapp.schemas.product", tmp_path / "schemas" / "product.py")
    routes = _load("tests.sampleapp.routes.product", tmp_path / "routes" / "product.py")
    yield tmp_path, routes
    for name in created:
        sys.modules.pop(name, None)


@pytest.fixture
def api_client(generated):
    _, routes = generated
    api = BoltAPI()
    routes.register_product_routes(api)
    user = get_user_model().objects.create_user(username="caller", password="x-Str0ng-pass!")
    return TestClient(api), {"Authorization": f"Bearer {create_token(user)}"}


def test_generated_files_are_valid(generated):
    tmp_path, _ = generated
    schema = (tmp_path / "schemas" / "product.py").read_text(encoding="utf-8")
    routes = (tmp_path / "routes" / "product.py").read_text(encoding="utf-8")
    tests = (tmp_path / "tests" / "test_product_api.py").read_text(encoding="utf-8")

    for source in (schema, routes, tests):
        compile(source, "<generated>", "exec")

    # Length limits come from the model; credentials never reach a schema.
    assert "name: Annotated[str, msgspec.Meta(max_length=200)]" in schema
    assert "price: Decimal" in schema
    assert "api_token" not in schema
    assert "api_token" not in routes
    assert "guards = [IsAuthenticated()]" in routes


def test_generated_api_is_closed_to_anonymous_callers(generated):
    _, routes = generated
    api = BoltAPI()
    routes.register_product_routes(api)
    client = TestClient(api)
    assert client.get("/api/products").status_code == 401
    assert client.get("/api/products/1").status_code == 401
    assert client.post("/api/products", json={}).status_code == 401
    assert client.patch("/api/products/1", json={}).status_code == 401
    assert client.delete("/api/products/1").status_code == 401


def test_generated_crud_round_trip(api_client):
    client, headers = api_client
    category = Category.objects.create(name="Tools")

    created = client.post(
        "/api/products",
        headers=headers,
        json={
            "name": "Hammer",
            "price": "12.50",
            "created_at": "2026-07-27T12:00:00Z",
            "category_id": category.pk,
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["name"] == "Hammer"
    assert body["price"] == "12.50"
    assert body["quantity"] == 0  # model default applied for an omitted field
    product_id = body["id"]

    fetched = client.get(f"/api/products/{product_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Hammer"
    assert "api_token" not in fetched.json()

    patched = client.patch(
        f"/api/products/{product_id}", headers=headers, json={"quantity": 9, "weight": None}
    )
    assert patched.status_code == 200
    assert patched.json()["quantity"] == 9
    stored = Product.objects.get(pk=product_id)
    assert (stored.quantity, stored.name, stored.price) == (9, "Hammer", Decimal("12.50"))

    for i in range(3):
        Product.objects.create(
            name=f"extra{i}", price=Decimal("1.00"), created_at=stored.created_at
        )
    first_page = client.get("/api/products?limit=2", headers=headers).json()
    assert len(first_page) == 2
    second_page = client.get(
        f"/api/products?limit=2&after={first_page[-1]['id']}", headers=headers
    ).json()
    assert [row["id"] for row in second_page] > [row["id"] for row in first_page]

    assert client.delete(f"/api/products/{product_id}", headers=headers).status_code == 204
    assert client.get(f"/api/products/{product_id}", headers=headers).status_code == 404
    assert client.delete(f"/api/products/{product_id}", headers=headers).status_code == 404
    assert client.patch(f"/api/products/{product_id}", headers=headers, json={}).status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {},  # required fields missing
        {"name": "x" * 201, "price": "1.00", "created_at": "2026-07-27T12:00:00Z"},
        {"name": "ok", "price": "not-a-number", "created_at": "2026-07-27T12:00:00Z"},
        {"name": "ok", "price": "1.00", "created_at": "yesterday"},
        {"name": "ok", "price": "1.00", "created_at": "2026-07-27T12:00:00Z", "id": 999},
        {"name": "ok", "price": "1.00", "created_at": "2026-07-27T12:00:00Z", "api_token": "x"},
    ],
)
def test_generated_api_validates_input(api_client, payload):
    client, headers = api_client
    response = client.post("/api/products", headers=headers, json=payload)
    assert response.status_code in (400, 422), response.text
    assert not Product.objects.exists()


def test_existing_files_are_not_overwritten_without_force(generated):
    with pytest.raises(CommandError, match="Refusing to overwrite"):
        call_command("generate_resource", "sampleapp.Product")
    call_command("generate_resource", "sampleapp.Product", force=True)


def test_command_requires_an_existing_model():
    with pytest.raises(CommandError, match="app_label.ModelName"):
        call_command("generate_resource", "Product")
    with pytest.raises(CommandError):
        call_command("generate_resource", "sampleapp.DoesNotExist")
