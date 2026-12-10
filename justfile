# django-lightning developer workflow tasks using uv exclusively

default:
    @just --list

# >>> template-only
# Scaffold a new project from this checkout (tracked files only)
new-project name dest="":
    cargo run --release --manifest-path cli/Cargo.toml -- new {{name}} {{ if dest == "" { "" } else { "-p " + dest } }} -t . --yes

# Build the Rust CLI tool (create-django-bolt)
build-cli:
    cargo build --manifest-path cli/Cargo.toml --release
# <<< template-only

# Sync the locked Python environment (with dev tools)
install:
    uv sync --frozen

# >>> rust
# Generate Rust struct definitions from Django models
rust-codegen:
    uv run manage.py generate_rust_models

# Compile the Rust extension in debug mode (fast rebuilds while editing Rust)
rust-dev: rust-codegen
    uv run maturin develop --uv

# Compile the Rust extension in release mode
rust-build:
    uv run maturin develop --uv --release

# Run unit tests for the Rust native core workspace
rust-test:
    cargo test --manifest-path rust_core/Cargo.toml

# Check Rust formatting and Clippy lints
rust-lint:
    cargo fmt --manifest-path rust_core/Cargo.toml --all --check
    cargo clippy --manifest-path rust_core/Cargo.toml --all-targets -- -D warnings
# <<< rust

# Benchmark one URL of an already running server (oha or wrk)
bench path="/health/live" duration="30s" connections="64":
    ./scripts/bench.sh {{path}} {{duration}} {{connections}}

# Run the full benchmark suite and print a Markdown report (starts its own server).
# Uses SQLite with one process unless DATABASE_URL points at PostgreSQL.
bench-all *args:
    uv sync --group bench
    uv run python benchmarks/run.py {{args}}

# >>> template-only
# Run `create-django-bolt adopt` in a plain Django + DRF project and verify it
adoption-smoke:
    cargo build --locked --manifest-path cli/Cargo.toml
    ./scripts/adoption-smoke.sh cli/target/debug/create-django-bolt

# Run the standalone Lightning Admin demo project (seeds on first run)
demo-admin:
    uv run examples/admin_demo/manage.py migrate
    uv run examples/admin_demo/manage.py seed_demo
    uv run examples/admin_demo/manage.py runbolt --dev
# <<< template-only

# Download, verify and vendor the pinned Alacris builds used by Lightning Admin
# (pass --check to only compare)
vendor-admin-ui *args:
    uv run python scripts/vendor_alacris.py {{args}}

# Run project environment and configuration diagnostics
doctor:
    uv run manage.py lightning_doctor

# Run local development server using django-bolt (runbolt) via uv
dev:
    uv run manage.py runbolt --dev

# Run all local development services concurrently (API + SAQ Worker)
dev-all:
    uv run python scripts/dev_launcher.py

# Seed synthetic test users and data for local development
seed count="50":
    uv run manage.py seed_db --users {{count}}

# Run the SAQ background job worker
worker:
    uv run saq app.tasks.settings

# Run database migrations via uv
migrate:
    uv run manage.py migrate

# Create new database migration via uv
makemigrations:
    uv run manage.py makemigrations

# List status of all registered async background data migrations
list-async-migrations:
    uv run manage.py async_migrate --list

# Run or enqueue an async background data migration
async-migrate name="":
    {{ if name == "" { "uv run manage.py async_migrate --all" } else { "uv run manage.py async_migrate --run " + name } }}

# Create a Django Admin superuser via uv
createsuperuser:
    uv run manage.py createsuperuser

# Collect static files (e.g. for Django Admin) via uv
collectstatic:
    uv run manage.py collectstatic --noinput

# Run automated tests with pytest (SQLite by default)
test:
    uv run pytest -v

# Run automated tests against Postgres (set DATABASE_URL or defaults to local compose DB)
test-postgres:
    DATABASE_URL="${DATABASE_URL:-postgres://lightning:lightningpass@127.0.0.1:5432/lightningdb}" \
    REDIS_URL="${REDIS_URL:-redis://127.0.0.1:6379/0}" \
    uv run pytest -v

# Run linting with ruff via uv
lint:
    uv run ruff check .

# Format Python code with ruff via uv
format:
    uv run ruff format .

# Check Python formatting without modifying files
format-check:
    uv run ruff format --check .

# Run static type checking with mypy via uv
check-types:
    uv run mypy app config django_lightning

# Run the full CI verification suite locally
check: lint format-check check-types test
    SECRET_KEY="$(uv run python -c 'import secrets; print(secrets.token_urlsafe(48))')" \
    DATABASE_URL="sqlite:////tmp/just-check.sqlite3" \
    ALLOWED_HOSTS="localhost" \
    SECURE_HSTS_SECONDS="31536000" \
    SECURE_HSTS_PRELOAD="1" \
    uv run manage.py check --deploy --fail-level WARNING
    rm -f /tmp/just-check.sqlite3
    DEBUG=1 uv run manage.py makemigrations --check --dry-run
    # >>> rust
    just rust-lint
    just rust-test
    # <<< rust

# Run dependency and security scanners locally
audit:
    uv export --frozen --no-hashes --no-emit-project -o /tmp/requirements.audit.txt
    uvx pip-audit -r /tmp/requirements.audit.txt --no-deps --disable-pip
    rm -f /tmp/requirements.audit.txt
    docker run --rm -i -v "${PWD}/.hadolint.yaml:/.hadolint.yaml:ro" hadolint/hadolint:latest < Dockerfile
    docker run --rm -v "${PWD}:/repo:ro" -w /repo zricethezav/gitleaks:v8.30.1 dir . --config .gitleaks.toml --no-banner
    docker run --rm -v "${PWD}:/work:ro" -w /work aquasec/trivy:latest config . --skip-dirs .venv,.git,k8s/examples --exit-code 1
    actionlint
    uvx zizmor --min-severity low .github/workflows
    just k8s-validate
    # >>> rust
    cargo audit --file rust_core/Cargo.lock
    # <<< rust
    # >>> template-only
    cargo audit --file cli/Cargo.lock
    # <<< template-only

# Start local dev services with Docker Compose
docker-dev:
    docker compose up --build

# Start production stack locally with docker-compose.prod.yml
docker-prod domain="localhost" email="admin@example.com":
    DOMAIN={{domain}} LETSENCRYPT_EMAIL={{email}} docker compose -f docker-compose.prod.yml up --build

# Stop local Docker Compose services and remove volumes
docker-down:
    docker compose down -v

# Build production Docker image locally (target: runner)
docker-build:
    docker build --target runner -t django-lightning:latest .

# Build development Docker image locally (target: dev)
docker-build-dev:
    docker build --target dev -t django-lightning:dev .

# Deploy to Fly.io
deploy-fly:
    fly deploy

# Validate Kubernetes manifests (kustomize builds, kubeconform, kube-linter)
k8s-validate:
    kubectl kustomize k8s > /dev/null
    kubectl kustomize k8s/bootstrap > /dev/null
    kubectl kustomize k8s/migrate > /dev/null
    kubectl kustomize k8s/dev > /dev/null
    docker run --rm -v "${PWD}:/work:ro" -w /work ghcr.io/yannh/kubeconform:latest -strict -summary -ignore-missing-schemas -skip Kustomization,Component k8s
    docker run --rm -v "${PWD}:/work:ro" -w /work stackrox/kube-linter:latest lint k8s

# First deployment only: namespace, service accounts and configuration
k8s-bootstrap:
    kubectl apply -k k8s/bootstrap

# Run schema migrations as a Job with the deployment image, and wait for it
k8s-migrate:
    kubectl -n django-lightning delete job django-lightning-migrate --ignore-not-found
    kubectl apply -k k8s/migrate
    kubectl -n django-lightning wait --for=condition=complete --timeout=300s job/django-lightning-migrate

# Apply production Kubernetes manifests (Kustomize base + standard Ingress)
k8s-apply:
    kubectl apply -f k8s/cert-manager-issuer.yaml
    kubectl apply -k k8s

# Apply production Kubernetes manifests with standalone Caddy gateway proxy
k8s-apply-caddy:
    kubectl apply -k k8s
    kubectl apply -f k8s/caddy-ingress.yaml

# Apply production Kubernetes manifests with Gateway API HTTPRoute
k8s-apply-gateway:
    kubectl apply -k k8s
    kubectl apply -f k8s/httproute.yaml

# Apply local development Kubernetes manifests
k8s-dev:
    kubectl apply -k k8s/dev

# Delete production Kubernetes manifests
k8s-delete:
    kubectl delete -k k8s
