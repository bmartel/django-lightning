---
name: django-bolt-kubernetes
description: Hardened Kubernetes manifests (Kustomize), pre-rollout migration Jobs, CPU-only HPA, Gateway API / Ingress / Caddy exposure, probes, NetworkPolicies, and secret management for django-bolt applications.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: kubernetes
  tags: [kubernetes, k8s, deployment, hpa, ingress, probes, cert-manager, letsencrypt, ssl, caddy, django-bolt]
---

# Django-Bolt Kubernetes Infrastructure

## Manifest Layout (`k8s/`)

Production manifests are assembled via Kustomize (`k8s/kustomization.yaml`) in the `django-lightning` namespace (enforcing Pod Security Standards `restricted`):

- `k8s/deployment.yaml`: API Deployment (`maxUnavailable: 0`; no `replicas`, the HPA owns the count).
- `k8s/deployment-worker.yaml`: SAQ worker Deployment (`["python", "-m", "saq", "app.tasks.settings"]`).
- `k8s/migrate/`: overlay with the pre-rollout schema migration Job (`django-lightning-migrate`).
- `k8s/bootstrap/`: namespace, ServiceAccounts and ConfigMap (applied first; also included by the main kustomization).
- `k8s/components/image/`: the application image and tag, shared by the workloads and the migration Job.
- `k8s/bootstrap/configmap.yaml`: Non-sensitive runtime configuration (`DEBUG: "0"`, `WEB_CONCURRENCY`, pool sizes, `LOG_FORMAT: "json"`) with the connection-budget calculation in its header.
- `k8s/examples/secret.example.yaml`: Secret template (never applied automatically by Kustomize).
- `k8s/hpa.yaml`: HorizontalPodAutoscaler (`minReplicas: 3`, `maxReplicas: 20`).
- `k8s/pdb.yaml`: PodDisruptionBudgets for API (`minAvailable: 2`) and worker (`minAvailable: 1`).
- `k8s/networkpolicy.yaml`: Default-deny `NetworkPolicy` with explicit ingress/egress allow rules.
- `k8s/service.yaml` & `k8s/bootstrap/serviceaccount.yaml`: `ClusterIP` Service (`80 -> 8000`) and dedicated ServiceAccounts with `automountServiceAccountToken: false`.
- Exposure (choose one in `k8s/kustomization.yaml`, `ingress.yaml` by default):
  - `k8s/httproute.yaml`: Gateway API `HTTPRoute` (recommended for new clusters).
  - `k8s/ingress.yaml` + `k8s/cert-manager-issuer.yaml`: Standard `networking.k8s.io/v1` `Ingress` with `cert-manager` (`ClusterIssuer` `letsencrypt-prod`).
  - `k8s/caddy-ingress.yaml`: Standalone non-root Caddy LoadBalancer proxy on unprivileged ports `8080`/`8443` with `caddy-data-pvc`.
- `k8s/dev/`: Local development Kustomize overlay (`kubectl apply -k k8s/dev`, `just k8s-dev`).

## Pod Hardening, Entrypoints & Probes

- **Container Security**: `runAsNonRoot: true`, `runAsUser: 10001`, `runAsGroup: 10001`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities: drop: ["ALL"]`, `seccompProfile: RuntimeDefault`, with an `emptyDir` mounted at `/tmp`.
- **API Command**: `["sh", "-c", "exec python manage.py runbolt --host 0.0.0.0 --port 8000 --processes \"${WEB_CONCURRENCY:-4}\""]`.
- **Health Probes**:
  - `startupProbe` and `livenessProbe`: `GET /health/live` (process-only, no DB/cache check).
  - `readinessProbe`: `GET /health/ready` (returns `503` when DB is unreachable, taking the pod out of service rotation without restarting it).
- **Autoscaling (`k8s/hpa.yaml`)**: Scales on **CPU only** (`averageUtilization: 70`). Memory-based scaling is intentionally omitted because Python/Rust RSS does not drop immediately after traffic spikes, which would prevent scale-down and cause oscillation.

## Deployment & Zero-Downtime Migration Workflow

1. **Bootstrap, then create the Secret** (first deployment only; see `k8s/examples/secret.example.yaml`):
   ```bash
   kubectl apply -k k8s/bootstrap
   kubectl -n django-lightning create secret generic django-lightning-secret \
     --from-literal=SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')" \
     --from-literal=DATABASE_URL="postgres://APP_USER:APP_PASSWORD@postgres-service:5432/lightningdb" \
     --from-literal=REDIS_URL="redis://redis-service:6379/0"
   ```

2. **Run pre-rollout schema migrations** with the same image as the deployments
   (set it once in `k8s/components/image/kustomization.yaml`). A Job's pod template is
   immutable, so the previous run is removed first:
   ```bash
   kubectl -n django-lightning delete job django-lightning-migrate --ignore-not-found
   kubectl apply -k k8s/migrate
   kubectl -n django-lightning wait --for=condition=complete --timeout=300s job/django-lightning-migrate
   ```
   (Or run `just k8s-migrate`.)

3. **Apply Manifests via Kustomize**:
   ```bash
   kubectl apply -f k8s/cert-manager-issuer.yaml
   kubectl apply -k k8s
   ```
   Shortcuts in `justfile`: `just k8s-bootstrap`, `just k8s-migrate`, `just k8s-apply`, `just k8s-apply-caddy`, `just k8s-apply-gateway`, `just k8s-dev`, `just k8s-validate`, `just k8s-delete`.

4. **Enqueue Post-Rollout Async Data Migrations**:
   Because `uv` is not present in the `runner` image, invoke `python manage.py` directly inside a running pod:
   ```bash
   kubectl -n django-lightning exec deploy/django-lightning -- \
     python manage.py async_migrate --enqueue <migration_name>
   ```
