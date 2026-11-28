---
name: agentic-task-orchestration
description: Workflow for executing tasks in isolated git worktrees, running Python and Rust verification suites, monitoring GitHub Actions CI, and merging pull requests.
compatibility: Agentic coding assistants executing multi-task feature catalogs.
metadata:
  category: workflow-orchestration
  tags: [git-worktree, task-execution, ci-cd, gh-cli, pr-review, autonomous-merge]
---

# Agentic Task Orchestration, CI Monitoring, & PR Merging

This skill describes the workflow for executing tasks in isolated git worktrees, verifying Python and Rust changes locally before committing, monitoring GitHub Actions CI, and merging pull requests.

## Core Operating Rules

1. **Worktree Isolation**: Perform feature work in an isolated git worktree rather than editing `main` directly:
   ```bash
   git worktree add -b feature/task-<id>-<slug> .worktrees/task-<id> main
   cd .worktrees/task-<id>
   uv sync --frozen
   ```
2. **Verify Before Committing**: Run the full local verification suite (`just check`, or the individual `ruff`, `mypy`, `pytest`, Django deploy/migration checks, and `cargo` checks) before committing.
3. **Line Length & Formatting**: `pyproject.toml` sets `line-length = 100` for `ruff`; format Python code with `uv run ruff format .` and Rust code with `cargo fmt --manifest-path rust_core/Cargo.toml --all`.
4. **No Unrequested Changes Outside Task Scope**: Respect file ownership boundaries and do not commit `.env` or generated secrets.

## Phase 1: Isolated Implementation & Local Checks

- Application code lives under `app/` (`models.py`, `routes/`, `schemas/`, `guards/`, `tasks.py`, `tests/`), reusable toolkit code under `django_lightning/`, configuration under `config/`, and native Rust crates under `rust_core/crates/`.
- Run targeted tests, then the full check suite:
  ```bash
  uv run pytest app/tests/test_<feature>.py -v
  just check
  ```
  `just check` runs:
  - `uv run ruff check .`
  - `uv run ruff format --check .`
  - `uv run mypy app config django_lightning`
  - `uv run pytest -v`
  - `manage.py check --deploy --fail-level WARNING`
  - `DEBUG=1 uv run manage.py makemigrations --check --dry-run`
  - `just rust-lint` (`cargo fmt --check` + `cargo clippy -- -D warnings`)
  - `just rust-test` (`cargo test --manifest-path rust_core/Cargo.toml`)
- If Kubernetes manifests changed, also run `just k8s-validate`.

## Phase 2: Commit, PR Creation, & Worktree Cleanup

If the repository has a task catalog under `.agents/tasks/`, update the corresponding task file status before committing.

```bash
git add <files>
git commit -m "feat(task-<id>): <concise summary>"
git push -u origin feature/task-<id>-<slug>

gh pr create \
  --title "feat(task-<id>): <Task Title>" \
  --body "## Summary
<Concise description of changes>

## Verification
- \`just check\`"
```

After the PR is merged, remove the worktree:

```bash
git worktree remove --force .worktrees/task-<id>
```

## Phase 3: CI Monitoring & Failure Diagnosis

Check status and inspect failed logs using `gh`:

```bash
gh pr checks <pr-number>
gh run list --limit 10
gh run view <run-id> --log-failed
```

Workflows defined in `.github/workflows/`:
- `ci.yml`:
  - `Python Lint, Types & Django Checks`
  - `Pytest (sqlite)` and `Pytest (postgres)`
  - `Rust Core (fmt, clippy, test)`
  - `Rust CLI (fmt, clippy, test)`
  - `Docker Production Image Smoke Test`
- `validate-k8s.yml`: `Validate & Lint Kubernetes Manifests`
- `security.yml`: `Python Dependency Audit (pip-audit)` and `Rust Core Vulnerability Audit`
- `semantic-release.yml`: Automated Semantic Release on `main` (uses `secrets.ADMIN_PAT`).

## Phase 4: Merging & Syncing `main`

Once required CI checks pass:

```bash
gh pr merge <pr-number> --squash --delete-branch
git checkout main
git pull --rebase origin main
```

For Dependabot PRs, merge passing updates or close superseded ones cleanly (`gh pr close <pr-number> -c "Superseded by main updates"`), then re-verify `main` with `just check`.
