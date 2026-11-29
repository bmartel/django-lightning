#!/usr/bin/env sh
# End-to-end check of the "adopt in an existing project" path.
#
# Creates a plain Django + Django REST Framework project in a temp directory,
# runs `create-django-bolt adopt` in it, installs the package that command
# placed in the project (compiling the Rust engine), follows docs/MIGRATING.md,
# and verifies that under `runbolt`:
#   - an existing sync Django view, a DRF endpoint and the admin still work;
#   - the health endpoints answer and report the native engine;
#   - a new django-bolt endpoint using the native engine returns the same rows
#     as the DRF endpoint.
#
# Usage:
#   cargo build --manifest-path cli/Cargo.toml
#   ./scripts/adoption-smoke.sh cli/target/debug/create-django-bolt
#
# The template is this checkout; only files tracked by git are used.

set -eu

CLI="${1:?usage: adoption-smoke.sh path/to/create-django-bolt}"
CLI="$(cd "$(dirname "$CLI")" && pwd)/$(basename "$CLI")"
TEMPLATE="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-18765}"
WORK="$(mktemp -d)"
SERVER_PID=""

cleanup() {
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT INT TERM

cd "$WORK"
uv venv --quiet
uv pip install --quiet "django>=6.1.3" djangorestframework
PY="$WORK/.venv/bin/python"

"$WORK/.venv/bin/django-admin" startproject legacy .

# Step 1 of the guide: add the package to the project and install it.
"$CLI" adopt . --template "$TEMPLATE" --yes
test -f vendor/django-lightning/pyproject.toml
test -d vendor/django-lightning/rust_core
uv pip install --quiet ./vendor/django-lightning
# A second run must refuse to overwrite, and --force must replace the copy.
if "$CLI" adopt . --template "$TEMPLATE" --yes > /dev/null 2>&1; then
  echo "FAIL: adopt overwrote an existing copy without --force" >&2
  exit 1
fi
"$CLI" adopt . --template "$TEMPLATE" --yes --force > /dev/null
"$PY" manage.py startapp shop

cat > shop/models.py <<'PYEOF'
from django.db import models


class Order(models.Model):
    customer = models.CharField(max_length=100)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    paid = models.BooleanField(default=False)
    placed_at = models.DateTimeField(auto_now_add=True)
PYEOF

cat > shop/views.py <<'PYEOF'
from django.http import JsonResponse
from rest_framework import serializers, viewsets

from .models import Order


def legacy_orders(request):
    return JsonResponse({"count": Order.objects.count(), "served_by": "django view"})


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ["id", "customer", "total", "paid", "placed_at"]


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Order.objects.order_by("id")
    serializer_class = OrderSerializer
PYEOF

cat > legacy/urls.py <<'PYEOF'
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from shop.views import OrderViewSet, legacy_orders

router = DefaultRouter()
router.register("orders", OrderViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("legacy/orders/", legacy_orders),
    path("drf/", include(router.urls)),
]
PYEOF

# Still step 1: add the apps.
cat >> legacy/settings.py <<'PYEOF'

INSTALLED_APPS += ["rest_framework", "shop", "django_bolt", "django_lightning"]
PYEOF

"$PY" manage.py makemigrations shop --verbosity 0
"$PY" manage.py migrate --verbosity 0
"$PY" manage.py shell -c "
from decimal import Decimal
from shop.models import Order
Order.objects.bulk_create(
    [Order(customer=f'cust{i}', total=Decimal('9.99') * i, paid=i % 2 == 0) for i in range(1, 6)]
)
"

# Steps 2 and 3: readiness report and entry point.
"$PY" manage.py lightning_doctor --strict > doctor.txt
"$PY" manage.py lightning_init > /dev/null

# Step 5: one endpoint ported to the native engine.
"$PY" - <<'PYEOF'
from pathlib import Path

path = Path("legacy/api.py")
marker = "# Everything else is handled by the existing Django URLconf"
ported = '''from django_lightning.native import native_json_response  # noqa: E402
from shop.models import Order  # noqa: E402


@api.get("/api/v2/orders")
async def orders_v2():
    queryset = Order.objects.order_by("id")
    return await native_json_response(queryset.values("id", "customer", "total", "paid", "placed_at"))


'''
source = path.read_text()
assert marker in source, "lightning_init template changed"
path.write_text(source.replace(marker, ported + marker))
PYEOF

"$PY" manage.py runbolt --host 127.0.0.1 --port "$PORT" > server.log 2>&1 &
SERVER_PID=$!

BASE="http://127.0.0.1:$PORT"
ready=0
for _ in $(seq 1 60); do
  if curl -fsS -o /dev/null "$BASE/health/live" 2>/dev/null; then
    ready=1
    break
  fi
  sleep 0.5
done
if [ "$ready" -ne 1 ]; then
  echo "FAIL: server did not start" >&2
  cat server.log >&2
  exit 1
fi

fetch() { curl -fsS "$BASE$1"; }

fetch /health/ready > ready.json
fetch /legacy/orders/ > legacy.json
fetch "/drf/orders/?format=json" > drf.json
fetch /api/v2/orders > native.json
fetch /admin/login/ > admin.html

"$PY" - <<'PYEOF'
import json
from pathlib import Path

ready = json.loads(Path("ready.json").read_text())
assert ready["status"] == "ok" and ready["database"] == "connected", ready
assert ready["native"] is True, "the adopted package's native engine is not active"

assert json.loads(Path("legacy.json").read_text()) == {"count": 5, "served_by": "django view"}

drf = json.loads(Path("drf.json").read_text())
native = json.loads(Path("native.json").read_text())
assert len(drf) == 5
# The ported endpoint returns exactly what the DRF endpoint returns.
assert native == drf, f"native and DRF output differ:\n{native[:1]}\n{drf[:1]}"

assert "Django site admin" in Path("admin.html").read_text()
assert "0 failed" in Path("doctor.txt").read_text()
print("adoption smoke test passed: legacy view, DRF, admin and a native endpoint all served by runbolt")
PYEOF
