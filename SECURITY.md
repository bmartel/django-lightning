# Security Policy

## Supported Versions

Security updates are applied to the current minor release series:

| Version | Supported          |
| ------- | ------------------ |
| 1.4.x   | :white_check_mark: |
| < 1.4   | :x:                |

## Reporting a Vulnerability

**Do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

Please report vulnerabilities privately through GitHub Security Advisories:

- **Report link:** <https://github.com/bmartel/django-lightning/security/advisories/new>

Include as much of the following as possible so we can reproduce and triage quickly:

- Affected component (`django_lightning`, `rust_core`, `create-django-bolt` CLI, starter auth/config, or deployment manifests)
- Version or commit SHA
- Reproduction steps or a minimal proof of concept
- Expected impact and any suggested mitigation

### Response Timeline

- **Acknowledgement:** within 48 hours
- **Initial triage & severity assessment:** within 5 business days
- **Remediation & coordinated disclosure:** prioritized by severity; we will coordinate a fix and release advisory before public disclosure

## Scope

In scope:

- The `django_lightning` Python package and `rust_core` native extension
- Authentication, JWT handling, permission guards, rate-limiting integration, and environment validation in the starter template (`app/`, `config/`)
- The `create-django-bolt` scaffolding CLI (`cli/`)
- Official container definitions and deployment manifests (`Dockerfile`, `docker-compose*.yml`, `Caddyfile*`, `k8s/`)

Out of scope:

- Deployments intentionally run with `DEBUG=1`, disabled TLS/HSTS, or modified security settings
- Vulnerabilities solely in upstream third-party dependencies with no exposure through `django-lightning` (please still notify us if a dependency update is needed)
