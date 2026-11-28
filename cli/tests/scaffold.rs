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
        "[project]\nname = \"django-lightning\"\n# >>> rust\n[build-system]\nbuild-backend = \"maturin\"\n# <<< rust\n# >>> template-only\n[tool.semantic_release]\n# <<< template-only\n",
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
