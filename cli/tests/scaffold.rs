use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};

static TEST_SEQ: AtomicU64 = AtomicU64::new(0);

struct TempDir {
    path: PathBuf,
}

impl TempDir {
    fn new(prefix: &str) -> Self {
        let seq = TEST_SEQ.fetch_add(1, Ordering::Relaxed);
        let dir = std::env::temp_dir().join(format!("{prefix}-{}-{seq}", std::process::id()));
        if dir.exists() {
            fs::remove_dir_all(&dir).unwrap();
        }
        fs::create_dir_all(&dir).unwrap();
        Self { path: dir }
    }

    fn path(&self) -> &Path {
        &self.path
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn cli_bin() -> &'static str {
    env!("CARGO_BIN_EXE_create-django-bolt")
}

fn create_git_fixture(root: &Path) {
    fs::create_dir_all(root.join("django_lightning")).unwrap();
    fs::create_dir_all(root.join("rust_core/src")).unwrap();
    fs::create_dir_all(root.join("app/routes")).unwrap();
    fs::create_dir_all(root.join("config")).unwrap();
    fs::create_dir_all(root.join(".github/workflows")).unwrap();
    fs::create_dir_all(root.join("cli/src")).unwrap();
    fs::create_dir_all(root.join("scripts")).unwrap();
    fs::create_dir_all(root.join("examples/admin_demo")).unwrap();
    fs::create_dir_all(root.join("docs/images/admin")).unwrap();

    fs::write(
        root.join("LICENSE"),
        "MIT License\nCopyright (c) 2026 Brandon Martel\n",
    )
    .unwrap();
    fs::write(root.join("CHANGELOG.md"), "# Changelog\n").unwrap();
    fs::write(root.join("SECURITY.md"), "# Security\n").unwrap();
    fs::write(root.join("cli/src/main.rs"), "fn main() {}\n").unwrap();
    fs::write(root.join("scripts/install-cli.sh"), "#!/bin/sh\n").unwrap();
    fs::write(root.join("scripts/install-cli.ps1"), "# ps1\n").unwrap();
    fs::write(root.join("examples/admin_demo/manage.py"), "# demo\n").unwrap();
    fs::write(root.join("docs/images/admin/dashboard.png"), "png").unwrap();
    fs::write(root.join("manage.py"), "#!/usr/bin/env python\n").unwrap();
    fs::write(
        root.join(".env.example"),
        "DEBUG=1\nJWT_ISSUER=django-lightning\n",
    )
    .unwrap();
    fs::write(
        root.join("README.md"),
        "# django-lightning\nhttps://github.com/bmartel/django-lightning.git\n",
    )
    .unwrap();
    fs::write(
        root.join("pyproject.toml"),
        "# >>> package-metadata\n[project]\nname = \"django-lightning\"\nversion = \"1.4.1\"\ndependencies = [\"django-bolt\"]\n# <<< package-metadata\n\n[project.optional-dependencies]\nstarter = [\"psycopg\"]\n\n# >>> package-metadata\n# >>> rust\n[build-system]\nbuild-backend = \"maturin\"\n# <<< rust\n# <<< package-metadata\n# >>> template-only\n[tool.semantic_release]\n# <<< template-only\n",
    )
    .unwrap();
    fs::write(
        root.join("uv.lock"),
        "[[package]]\nname = \"django-lightning\"\nsource = { editable = \".\" }\n[package.dev-dependencies]\ndev = [\n    { name = \"maturin\" },\n    { name = \"pytest\" },\n]\n",
    )
    .unwrap();
    fs::write(
        root.join("django_lightning/__init__.py"),
        "__version__ = '1.4.1'\n",
    )
    .unwrap();
    fs::write(root.join("rust_core/src/lib.rs"), "// rust\n").unwrap();
    fs::write(
        root.join("app/api.py"),
        "import django_lightning\nTITLE = 'Django Lightning API'\n",
    )
    .unwrap();
    fs::write(
        root.join("config/settings.py"),
        "INSTALLED_APPS = ['django_lightning']\n",
    )
    .unwrap();
    fs::write(root.join(".github/workflows/ci.yml"), "name: CI\n").unwrap();
    fs::write(
        root.join(".github/workflows/release.yml"),
        "name: Release\n",
    )
    .unwrap();
    fs::write(
        root.join(".github/workflows/semantic-release.yml"),
        "name: SemRel\n",
    )
    .unwrap();

    // Commit tracked files and add untracked junk that must not be copied.
    assert!(
        Command::new("git")
            .args(["init"])
            .current_dir(root)
            .status()
            .unwrap()
            .success()
    );
    assert!(
        Command::new("git")
            .args(["config", "user.email", "ci@example.com"])
            .current_dir(root)
            .status()
            .unwrap()
            .success()
    );
    assert!(
        Command::new("git")
            .args(["config", "user.name", "CI"])
            .current_dir(root)
            .status()
            .unwrap()
            .success()
    );
    assert!(
        Command::new("git")
            .args(["add", "."])
            .current_dir(root)
            .status()
            .unwrap()
            .success()
    );
    assert!(
        Command::new("git")
            .args(["commit", "-m", "init"])
            .current_dir(root)
            .status()
            .unwrap()
            .success()
    );

    fs::write(root.join("untracked_notes.txt"), "secret local note").unwrap();
    fs::write(root.join(".env"), "SECRET_KEY=do-not-copy").unwrap();
}

#[test]
fn integration_scaffolds_with_rust_and_excludes_untracked_and_template_only() {
    let fixture = TempDir::new("cli-int-src");
    create_git_fixture(fixture.path());

    let out_root = TempDir::new("cli-int-out-rust");
    let dest = out_root.path().join("my-service");

    let output = Command::new(cli_bin())
        .args([
            "new",
            "My Service",
            "-p",
            dest.to_str().unwrap(),
            "-t",
            fixture.path().to_str().unwrap(),
            "--yes",
        ])
        .output()
        .unwrap();

    assert!(
        output.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("cp .env.example .env"));
    assert!(stdout.contains("uv sync"));
    assert!(stdout.contains("rust_core"));
    assert!(stdout.contains("uv run manage.py migrate"));
    assert!(stdout.contains("uv run manage.py runbolt --dev"));

    // Untracked and template-only files must be absent.
    assert!(!dest.join("untracked_notes.txt").exists());
    assert!(!dest.join(".env").exists());
    assert!(!dest.join("cli").exists());
    assert!(!dest.join("CHANGELOG.md").exists());
    assert!(!dest.join("SECURITY.md").exists());
    assert!(!dest.join("LICENSE").exists());
    assert!(!dest.join(".github/workflows/release.yml").exists());
    assert!(!dest.join(".github/workflows/semantic-release.yml").exists());
    assert!(!dest.join("examples").exists());
    assert!(!dest.join("docs/images").exists());

    // Expected files exist and are transformed properly.
    assert!(dest.join(".git").is_dir());
    assert!(dest.join("rust_core/src/lib.rs").is_file());
    assert!(dest.join("django_lightning/LICENSE").is_file());
    assert!(dest.join(".github/workflows/ci.yml").is_file());

    let readme = fs::read_to_string(dest.join("README.md")).unwrap();
    assert!(readme.contains("# my-service"));
    assert!(readme.contains("https://github.com/bmartel/django-lightning.git"));

    let pyproject = fs::read_to_string(dest.join("pyproject.toml")).unwrap();
    assert!(pyproject.contains("name = \"my-service\""));
    assert!(pyproject.contains("[build-system]"));
    assert!(!pyproject.contains(">>> rust"));
    assert!(!pyproject.contains("semantic_release"));
}

#[test]
fn integration_scaffolds_positional_no_rust_no_ci() {
    let fixture = TempDir::new("cli-int-src2");
    create_git_fixture(fixture.path());

    let out_root = TempDir::new("cli-int-out-norust");
    let dest = out_root.path().join("alpha-api");

    let output = Command::new(cli_bin())
        .args([
            "alpha_api",
            "-p",
            dest.to_str().unwrap(),
            "-t",
            fixture.path().to_str().unwrap(),
            "--no-rust",
            "--no-github-actions",
        ])
        .output()
        .unwrap();

    assert!(
        output.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert!(!dest.join("rust_core").exists());
    assert!(!dest.join(".github").exists());

    let pyproject = fs::read_to_string(dest.join("pyproject.toml")).unwrap();
    assert!(pyproject.contains("name = \"alpha-api\""));
    assert!(!pyproject.contains("[build-system]"));
    assert!(pyproject.contains("[tool.uv]\npackage = false\n"));

    let lock = fs::read_to_string(dest.join("uv.lock")).unwrap();
    assert!(lock.contains("name = \"alpha-api\""));
    assert!(lock.contains("source = { virtual = \".\" }"));
    assert!(!lock.contains("maturin"));
}

#[test]
fn integration_rejects_bad_name_and_non_empty_dest() {
    let fixture = TempDir::new("cli-int-src3");
    create_git_fixture(fixture.path());

    let out_root = TempDir::new("cli-int-out-err");
    let dest = out_root.path().join("valid-app");
    fs::create_dir_all(&dest).unwrap();
    fs::write(dest.join("existing.txt"), "keep").unwrap();

    let bad_name = Command::new(cli_bin())
        .args([
            "new",
            "../../evil",
            "-p",
            out_root.path().join("other").to_str().unwrap(),
            "-t",
            fixture.path().to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(!bad_name.status.success());

    let non_empty = Command::new(cli_bin())
        .args([
            "new",
            "valid-app",
            "-p",
            dest.to_str().unwrap(),
            "-t",
            fixture.path().to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(!non_empty.status.success());
}

#[test]
fn integration_clones_git_url_to_temp_and_scaffolds_cleanly() {
    let fixture = TempDir::new("cli-int-url-src");
    create_git_fixture(fixture.path());

    let out_root = TempDir::new("cli-int-url-out");
    let dest = out_root.path().join("cloned-app");
    let git_url = format!("file://{}", fixture.path().display());

    let output = Command::new(cli_bin())
        .args([
            "new",
            "cloned-app",
            "-p",
            dest.to_str().unwrap(),
            "-t",
            &git_url,
            "--yes",
        ])
        .output()
        .unwrap();

    assert!(
        output.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert!(dest.join("pyproject.toml").is_file());
    assert!(dest.join("django_lightning/LICENSE").is_file());
    assert!(!dest.join("cli").exists());
    assert!(!dest.join("untracked_notes.txt").exists());
}

/// An existing Django project is anything with a `manage.py`.
fn create_existing_project(root: &Path) {
    fs::create_dir_all(root.join("shop")).unwrap();
    fs::write(root.join("manage.py"), "#!/usr/bin/env python\n").unwrap();
    fs::write(root.join("shop/models.py"), "# existing code\n").unwrap();
}

fn run_adopt(project: &Path, template: &Path, extra: &[&str]) -> std::process::Output {
    let mut args = vec![
        "adopt",
        project.to_str().unwrap(),
        "-t",
        template.to_str().unwrap(),
        "--yes",
    ];
    args.extend_from_slice(extra);
    Command::new(cli_bin()).args(args).output().unwrap()
}

#[test]
fn integration_adopt_adds_an_installable_package_to_an_existing_project() {
    let fixture = TempDir::new("cli-adopt-src");
    create_git_fixture(fixture.path());
    let project = TempDir::new("cli-adopt-project");
    create_existing_project(project.path());

    let output = run_adopt(project.path(), fixture.path(), &[]);
    assert!(
        output.status.success(),
        "adopt failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );

    let vendored = project.path().join("vendor/django-lightning");
    assert!(vendored.join("django_lightning/__init__.py").is_file());
    assert!(vendored.join("rust_core/src/lib.rs").is_file());
    assert!(vendored.join("LICENSE").is_file());
    assert!(
        fs::read_to_string(vendored.join("README.md"))
            .unwrap()
            .contains("django-lightning 1.4.1")
    );

    // Only the package's own metadata: no starter extras, release settings or markers.
    let pyproject = fs::read_to_string(vendored.join("pyproject.toml")).unwrap();
    assert!(pyproject.contains("name = \"django-lightning\""));
    assert!(pyproject.contains("dependencies = [\"django-bolt\"]"));
    assert!(pyproject.contains("build-backend = \"maturin\""));
    assert!(!pyproject.contains("starter"));
    assert!(!pyproject.contains("semantic_release"));
    assert!(!pyproject.contains(">>>") && !pyproject.contains("<<<"));

    // Nothing else from the template, and the project's own files are untouched.
    assert!(!project.path().join("app").exists());
    assert!(!project.path().join("config").exists());
    assert!(!project.path().join("pyproject.toml").exists());
    assert!(!vendored.join("untracked_notes.txt").exists());
    assert_eq!(
        fs::read_to_string(project.path().join("shop/models.py")).unwrap(),
        "# existing code\n"
    );

    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("pip install ./vendor/django-lightning"));
}

#[test]
fn integration_adopt_without_rust_uses_a_pure_python_build() {
    let fixture = TempDir::new("cli-adopt-src-norust");
    create_git_fixture(fixture.path());
    let project = TempDir::new("cli-adopt-project-norust");
    create_existing_project(project.path());
    fs::write(project.path().join("uv.lock"), "version = 1\n").unwrap();

    let output = run_adopt(
        project.path(),
        fixture.path(),
        &["--no-rust", "--dest", "third_party/lightning"],
    );
    assert!(output.status.success());

    let vendored = project.path().join("third_party/lightning");
    assert!(vendored.join("django_lightning/__init__.py").is_file());
    assert!(!vendored.join("rust_core").exists());
    let pyproject = fs::read_to_string(vendored.join("pyproject.toml")).unwrap();
    assert!(pyproject.contains("build-backend = \"setuptools.build_meta\""));
    assert!(!pyproject.contains("maturin"));

    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("uv add ./third_party/lightning"));
    assert!(stdout.contains("uv run python manage.py migrate"));
}

#[test]
fn integration_adopt_replaces_an_existing_copy_only_with_force() {
    let fixture = TempDir::new("cli-adopt-src-force");
    create_git_fixture(fixture.path());
    let project = TempDir::new("cli-adopt-project-force");
    create_existing_project(project.path());

    assert!(
        run_adopt(project.path(), fixture.path(), &["--no-rust"])
            .status
            .success()
    );
    let vendored = project.path().join("vendor/django-lightning");
    fs::write(vendored.join("stale.txt"), "left over from an old version").unwrap();

    let refused = run_adopt(project.path(), fixture.path(), &[]);
    assert!(!refused.status.success());
    assert!(String::from_utf8_lossy(&refused.stderr).contains("--force"));
    assert!(vendored.join("stale.txt").exists());
    assert!(!vendored.join("rust_core").exists());

    let replaced = run_adopt(project.path(), fixture.path(), &["--force"]);
    assert!(replaced.status.success());
    assert!(String::from_utf8_lossy(&replaced.stdout).contains("Updated"));
    assert!(!vendored.join("stale.txt").exists());
    assert!(vendored.join("rust_core/src/lib.rs").is_file());
    // No staging directory is left beside the package.
    let leftovers: Vec<_> = fs::read_dir(project.path().join("vendor"))
        .unwrap()
        .map(|entry| entry.unwrap().file_name())
        .collect();
    assert_eq!(leftovers.len(), 1, "unexpected entries: {leftovers:?}");
}

#[test]
fn integration_adopt_rejects_unsuitable_targets() {
    let fixture = TempDir::new("cli-adopt-src-err");
    create_git_fixture(fixture.path());

    // Not a Django project.
    let empty = TempDir::new("cli-adopt-empty");
    let output = run_adopt(empty.path(), fixture.path(), &[]);
    assert!(!output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("manage.py"));
    assert!(!empty.path().join("vendor").exists());

    // A project created by `new` already carries the package at the top level.
    let scaffolded = TempDir::new("cli-adopt-scaffolded");
    create_existing_project(scaffolded.path());
    fs::create_dir_all(scaffolded.path().join("django_lightning")).unwrap();
    let output = run_adopt(scaffolded.path(), fixture.path(), &[]);
    assert!(!output.status.success());
    assert!(!scaffolded.path().join("vendor").exists());

    // The destination must stay inside the project.
    let project = TempDir::new("cli-adopt-escape");
    create_existing_project(project.path());
    let output = run_adopt(project.path(), fixture.path(), &["--dest", "../outside"]);
    assert!(!output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("--dest"));

    // A template without marked package metadata is refused, leaving nothing behind.
    let old_template = TempDir::new("cli-adopt-old-template");
    fs::create_dir_all(old_template.path().join("django_lightning")).unwrap();
    fs::write(old_template.path().join("django_lightning/__init__.py"), "").unwrap();
    fs::write(
        old_template.path().join("pyproject.toml"),
        "[project]\nname = \"x\"\n",
    )
    .unwrap();
    let output = run_adopt(project.path(), old_template.path(), &["--no-rust"]);
    assert!(!output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("package-metadata"));
    assert!(!project.path().join("vendor/django-lightning").exists());
}
