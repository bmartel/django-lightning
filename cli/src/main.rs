use anyhow::{Context, Result, bail};
use clap::{Args, Parser, Subcommand};
use colored::*;
use dialoguer::{Confirm, Input};
use std::fs;
use std::io::IsTerminal;
use std::path::{Component, Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};
use walkdir::WalkDir;

const REPO_URL: &str = "https://github.com/bmartel/django-lightning.git";
const TEMPLATE_IMAGE: &str = "ghcr.io/bmartel/django-lightning";
const IMAGE_REGISTRY_PLACEHOLDER: &str = "ghcr.io/your-org/";

const GUIDE_URL: &str = "https://github.com/bmartel/django-lightning/blob/main/docs/MIGRATING.md";

/// Where `adopt` places the package inside an existing project.
const DEFAULT_VENDOR_DIR: &str = "vendor/django-lightning";
const PACKAGE_DIR: &str = "django_lightning";
const RUST_DIR: &str = "rust_core";

/// Build configuration for a copy of the package without the Rust engine. The
/// template only describes the maturin build, which needs the Rust sources.
const PURE_PYTHON_BUILD_SYSTEM: &str = "\
[build-system]
requires = [\"setuptools>=77\"]
build-backend = \"setuptools.build_meta\"

[tool.setuptools.packages.find]
include = [\"django_lightning*\"]

[tool.setuptools.package-data]
django_lightning = [\"py.typed\", \"*.pyi\", \"static/**/*\", \"templates/**/*\"]
";

const PROTECTED_URLS: &[&str] = &[
    "raw.githubusercontent.com/bmartel/django-lightning",
    "github.com/bmartel/django-lightning",
];

const RESERVED_NAMES: &[&str] = &[
    "app",
    "config",
    "tests",
    "django-lightning",
    "django",
    "test",
];

const IGNORED_DIRS: &[&str] = &[
    ".git",
    "git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "staticfiles",
    "scratch",
    "target",
    ".worktrees",
    "node_modules",
    "build",
    "dist",
    ".eggs",
    "htmlcov",
];

const IGNORED_FILES: &[&str] = &[
    ".env",
    ".dev-secret-key",
    "db.sqlite3",
    "db.sqlite3-journal",
    "db.sqlite3-wal",
    "db.sqlite3-shm",
    ".test-db.sqlite3",
    ".DS_Store",
    ".coverage",
];

const IGNORED_EXTENSIONS: &[&str] = &[
    "pyc",
    "pyo",
    "so",
    "pyd",
    "dylib",
    "dll",
    "sqlite3",
    "sqlite3-journal",
    "sqlite3-wal",
    "sqlite3-shm",
];

const TEMPLATE_ONLY_PATHS: &[&str] = &[
    "CHANGELOG.md",
    "SECURITY.md",
    "LICENSE",
    ".github/workflows/release.yml",
    ".github/workflows/semantic-release.yml",
    "scripts/install-cli.sh",
    "scripts/install-cli.ps1",
    "scripts/create-project.py",
    "scripts/adoption-smoke.sh",
    "scripts/sync-lock-versions.py",
];

const TEMPLATE_ONLY_DIRS: &[&str] = &["examples", "docs/images"];

const FALLBACK_MIT_LICENSE: &str = "\
MIT License

Copyright (c) 2026 Brandon Martel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the \"Software\"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
";

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Args, Debug, Clone)]
struct ScaffoldArgs {
    /// Project name (lowercase letters, digits, and single hyphens)
    #[arg(value_name = "PROJECT_NAME")]
    name: Option<String>,

    /// Destination directory
    #[arg(short, long)]
    path: Option<PathBuf>,

    /// Custom template directory or repository URL
    #[arg(short, long)]
    template: Option<String>,

    /// Include preconfigured GitHub Actions CI/CD workflows
    #[arg(long, default_value_t = false)]
    github_actions: bool,

    /// Exclude GitHub Actions CI/CD workflows (.github/)
    #[arg(long, default_value_t = false, conflicts_with = "github_actions")]
    no_github_actions: bool,

    /// Exclude native Rust extension core (rust_core)
    #[arg(long, default_value_t = false)]
    no_rust: bool,

    /// Non-interactive mode: accept defaults without prompting
    #[arg(short = 'y', long, default_value_t = false)]
    yes: bool,
}

#[derive(Args, Debug, Clone)]
struct AdoptArgs {
    /// Existing Django project directory (the one containing manage.py)
    #[arg(value_name = "PROJECT_DIR", default_value = ".")]
    project: PathBuf,

    /// Custom template directory or repository URL
    #[arg(short, long)]
    template: Option<String>,

    /// Where to place the package, relative to the project directory
    #[arg(long, value_name = "DIR", default_value = DEFAULT_VENDOR_DIR)]
    dest: PathBuf,

    /// Leave out the Rust query engine (native helpers then serve through the ORM)
    #[arg(long, default_value_t = false)]
    no_rust: bool,

    /// Replace an existing copy; use this to update to a newer version
    #[arg(long, default_value_t = false)]
    force: bool,

    /// Non-interactive mode: accept defaults without prompting
    #[arg(short = 'y', long, default_value_t = false)]
    yes: bool,
}

#[derive(Parser, Debug)]
#[command(
    name = "create-django-bolt",
    author,
    version,
    about = "Create Django-Bolt projects, and add django-lightning to existing Django projects"
)]
struct Cli {
    #[command(subcommand)]
    command: Option<Commands>,

    #[command(flatten)]
    args: ScaffoldArgs,
}

#[derive(Subcommand, Debug)]
enum Commands {
    /// Scaffold a new Django-Bolt project
    New(ScaffoldArgs),
    /// Add django-lightning to an existing Django project
    Adopt(AdoptArgs),
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct ProjectNames {
    slug: String,
    snake: String,
    title: String,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum MarkerKind {
    TemplateOnly,
    Rust,
    /// Parts of `pyproject.toml` that describe the `django_lightning` package
    /// itself, as opposed to the starter project around it.
    PackageMetadata,
}

impl MarkerKind {
    const ALL: [MarkerKind; 3] = [
        MarkerKind::TemplateOnly,
        MarkerKind::Rust,
        MarkerKind::PackageMetadata,
    ];

    fn label(self) -> &'static str {
        match self {
            MarkerKind::TemplateOnly => "template-only",
            MarkerKind::Rust => "rust",
            MarkerKind::PackageMetadata => "package-metadata",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum MarkerMode {
    /// The file as a new project receives it.
    Project,
    /// Only the regions marked as package metadata.
    PackageMetadata,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum PackageManager {
    Uv,
    Poetry,
    Pipenv,
    Pip,
}

impl PackageManager {
    fn detect(project_dir: &Path) -> Self {
        let pyproject = fs::read_to_string(project_dir.join("pyproject.toml")).unwrap_or_default();
        if project_dir.join("uv.lock").is_file() || pyproject.contains("[tool.uv") {
            PackageManager::Uv
        } else if project_dir.join("poetry.lock").is_file() || pyproject.contains("[tool.poetry") {
            PackageManager::Poetry
        } else if project_dir.join("Pipfile").is_file() {
            PackageManager::Pipenv
        } else {
            PackageManager::Pip
        }
    }

    fn install_command(self, package_path: &str) -> String {
        match self {
            PackageManager::Uv => format!("uv add {package_path}"),
            PackageManager::Poetry => format!("poetry add {package_path}"),
            PackageManager::Pipenv => format!("pipenv install {package_path}"),
            PackageManager::Pip => format!("pip install {package_path}"),
        }
    }

    fn python(self) -> &'static str {
        match self {
            PackageManager::Uv => "uv run python",
            PackageManager::Poetry => "poetry run python",
            PackageManager::Pipenv => "pipenv run python",
            PackageManager::Pip => "python",
        }
    }
}

struct TempDir {
    path: PathBuf,
}

impl TempDir {
    /// Create a fresh private directory under the system temp dir.
    ///
    /// The name is unpredictable and the directory is created exclusively (never
    /// reusing or clearing an existing path), so another local user cannot
    /// pre-create it or plant files where the template will be cloned.
    fn new(prefix: &str) -> Result<Self> {
        use std::hash::{BuildHasher, Hasher};

        let base = std::env::temp_dir();
        for _ in 0..16 {
            // `RandomState` is seeded from OS randomness once per process; mixing in
            // a counter and the clock gives a different value on every attempt.
            let mut hasher = std::collections::hash_map::RandomState::new().build_hasher();
            hasher.write_u32(std::process::id());
            hasher.write_u64(TEMP_COUNTER.fetch_add(1, Ordering::Relaxed));
            if let Ok(elapsed) = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            {
                hasher.write_u128(elapsed.as_nanos());
            }
            let dir = base.join(format!("{prefix}-{:016x}", hasher.finish()));

            let mut builder = fs::DirBuilder::new();
            #[cfg(unix)]
            {
                use std::os::unix::fs::DirBuilderExt;
                builder.mode(0o700);
            }
            match builder.create(&dir) {
                Ok(()) => return Ok(Self { path: dir }),
                Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => continue,
                Err(err) => {
                    return Err(err)
                        .with_context(|| format!("Failed to create temp dir '{}'", dir.display()));
                }
            }
        }
        bail!(
            "Could not create a unique temporary directory in '{}'",
            base.display()
        )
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

enum TemplateSource {
    Local(PathBuf),
    Cloned(TempDir),
}

impl TemplateSource {
    fn path(&self) -> &Path {
        match self {
            TemplateSource::Local(p) => p,
            TemplateSource::Cloned(tmp) => tmp.path(),
        }
    }
}

fn validate_project_name(raw: &str) -> Result<ProjectNames> {
    let normalized = raw.trim().to_lowercase().replace(['_', ' '], "-");

    if normalized.is_empty() {
        bail!("Project name cannot be empty.");
    }
    if normalized.len() > 63 {
        bail!(
            "Project name '{}' is too long ({} chars; max 63).",
            normalized,
            normalized.len()
        );
    }

    let bytes = normalized.as_bytes();
    if !bytes[0].is_ascii_lowercase() {
        bail!(
            "Invalid project name '{}': must start with a lowercase ASCII letter (a-z).",
            raw.trim()
        );
    }

    if !bytes
        .iter()
        .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || *b == b'-')
    {
        bail!(
            "Invalid project name '{}': normalized '{}' may only contain lowercase letters, digits, and single hyphens (matching ^[a-z][a-z0-9-]{{0,62}}$).",
            raw.trim(),
            normalized
        );
    }

    if normalized.ends_with('-') || normalized.contains("--") {
        bail!(
            "Invalid project name '{}': normalized '{}' must not have a leading, trailing, or double hyphen.",
            raw.trim(),
            normalized
        );
    }

    if RESERVED_NAMES.contains(&normalized.as_str()) {
        bail!(
            "Project name '{}' is reserved because it collides with packages in the template tree ({}).",
            normalized,
            RESERVED_NAMES.join(", ")
        );
    }

    let snake = normalized.replace('-', "_");
    let title = normalized
        .split('-')
        .map(|part| {
            let mut chars = part.chars();
            match chars.next() {
                Some(first) => {
                    let mut word = first.to_uppercase().to_string();
                    word.push_str(chars.as_str());
                    word
                }
                None => String::new(),
            }
        })
        .collect::<Vec<_>>()
        .join(" ");

    Ok(ProjectNames {
        slug: normalized,
        snake,
        title,
    })
}

fn is_dir_empty(path: &Path) -> Result<bool> {
    if !path.exists() {
        return Ok(true);
    }
    if !path.is_dir() {
        bail!(
            "Destination '{}' exists and is not a directory.",
            path.display()
        );
    }
    let mut entries = fs::read_dir(path)
        .with_context(|| format!("Failed to read destination directory '{}'", path.display()))?;
    Ok(entries.next().is_none())
}

fn is_git_url(spec: &str) -> bool {
    if spec.starts_with('-') {
        return false;
    }
    spec.starts_with("https://")
        || spec.starts_with("http://")
        || spec.starts_with("ssh://")
        || spec.starts_with("git://")
        || spec.starts_with("file://")
        || spec.starts_with("git@")
        || spec.ends_with(".git")
}

fn is_template_checkout(dir: &Path) -> bool {
    dir.join("manage.py").exists()
        && dir.join("pyproject.toml").exists()
        && dir.join("django_lightning").exists()
}

fn clone_repo_to_temp(url: &str) -> Result<TempDir> {
    println!(
        "  {}",
        format!("Downloading template from {}...", url).dimmed()
    );
    let temp = TempDir::new("create-django-bolt-template")?;
    let status = Command::new("git")
        // `--` ends option parsing: the URL can never be read as a git option.
        .args(["clone", "--depth", "1", "--", url, "."])
        .current_dir(temp.path())
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .status()
        .context("Failed to execute 'git clone' (is git installed?)")?;

    if !status.success() {
        bail!("Failed to clone template repository from '{}'", url);
    }
    Ok(temp)
}

fn resolve_template_source(
    template_opt: Option<&str>,
    current_dir: &Path,
) -> Result<TemplateSource> {
    if let Some(spec) = template_opt {
        let candidate = PathBuf::from(spec);
        if candidate.exists() {
            if !candidate.is_dir() {
                bail!(
                    "Template path '{}' is not a directory.",
                    candidate.display()
                );
            }
            return Ok(TemplateSource::Local(candidate));
        }
        if is_git_url(spec) {
            return Ok(TemplateSource::Cloned(clone_repo_to_temp(spec)?));
        }
        bail!("Template path '{}' does not exist!", spec);
    }

    if is_template_checkout(current_dir) {
        return Ok(TemplateSource::Local(current_dir.to_path_buf()));
    }

    Ok(TemplateSource::Cloned(clone_repo_to_temp(REPO_URL)?))
}

fn is_safe_relative_path(rel_path: &Path) -> bool {
    let mut has_normal = false;
    for comp in rel_path.components() {
        match comp {
            Component::Normal(_) => has_normal = true,
            Component::ParentDir
            | Component::RootDir
            | Component::Prefix(_)
            | Component::CurDir => {
                return false;
            }
        }
    }
    has_normal
}

fn collect_git_tracked_files(src_dir: &Path) -> Result<Vec<PathBuf>> {
    let output = Command::new("git")
        .args(["ls-files", "-z"])
        .current_dir(src_dir)
        .output()
        .with_context(|| format!("Failed to run 'git ls-files' in '{}'", src_dir.display()))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        bail!(
            "Failed to enumerate tracked files with 'git ls-files' in '{}': {}",
            src_dir.display(),
            stderr.trim()
        );
    }

    let mut files = Vec::new();
    for raw_entry in output.stdout.split(|b| *b == 0) {
        if raw_entry.is_empty() {
            continue;
        }
        let rel_str = std::str::from_utf8(raw_entry).with_context(|| {
            format!(
                "Non-UTF-8 path returned by 'git ls-files' in '{}'",
                src_dir.display()
            )
        })?;
        let rel_path = PathBuf::from(rel_str);
        if !is_safe_relative_path(&rel_path) {
            bail!(
                "Refusing unsafe tracked path '{}' in '{}'",
                rel_path.display(),
                src_dir.display()
            );
        }

        let full_path = src_dir.join(&rel_path);
        // Skip unstaged deletions and non-regular entries (e.g. gitlinks/submodules).
        match fs::symlink_metadata(&full_path) {
            Ok(meta) if meta.is_file() => files.push(rel_path),
            Ok(meta) if meta.file_type().is_symlink() => {
                if let Ok(resolved) = fs::canonicalize(&full_path)
                    && let Ok(canon_src) = fs::canonicalize(src_dir)
                    && resolved.starts_with(&canon_src)
                    && resolved.is_file()
                {
                    files.push(rel_path);
                }
            }
            _ => {}
        }
    }

    files.sort();
    files.dedup();
    Ok(files)
}

fn is_ignored_dir_name(name: &str) -> bool {
    IGNORED_DIRS.contains(&name) || name.ends_with(".egg-info")
}

fn is_ignored_file_name(name: &str) -> bool {
    if IGNORED_FILES.contains(&name) {
        return true;
    }
    if let Some(ext) = Path::new(name).extension().and_then(|e| e.to_str()) {
        return IGNORED_EXTENSIONS.contains(&ext);
    }
    false
}

fn collect_walkdir_files(src_dir: &Path, dest_dir: &Path) -> Result<Vec<PathBuf>> {
    let canon_src = fs::canonicalize(src_dir).ok();
    let canon_dest = fs::canonicalize(dest_dir).ok();
    let mut files = Vec::new();

    let walker = WalkDir::new(src_dir)
        .follow_links(false)
        .into_iter()
        .filter_entry(|entry| {
            if entry.depth() == 0 {
                return true;
            }
            let name = entry.file_name().to_string_lossy();
            if entry.file_type().is_dir() {
                if is_ignored_dir_name(&name) {
                    return false;
                }
                if let (Some(src_root), Some(dst_root)) = (&canon_src, &canon_dest)
                    && dst_root.starts_with(src_root)
                    && entry.path() == dst_root.as_path()
                {
                    return false;
                }
            }
            true
        });

    for entry_res in walker {
        let entry = entry_res.with_context(|| {
            format!(
                "Failed while walking template directory '{}'",
                src_dir.display()
            )
        })?;
        if !entry.file_type().is_file() {
            continue;
        }

        let rel_path = entry
            .path()
            .strip_prefix(src_dir)
            .with_context(|| format!("Failed to strip prefix '{}'", src_dir.display()))?
            .to_path_buf();

        if !is_safe_relative_path(&rel_path) {
            continue;
        }

        let file_name = entry.file_name().to_string_lossy();
        if is_ignored_file_name(&file_name) {
            continue;
        }

        files.push(rel_path);
    }

    files.sort();
    files.dedup();
    Ok(files)
}

fn enumerate_source_files(src_dir: &Path, dest_dir: &Path) -> Result<Vec<PathBuf>> {
    if src_dir.join(".git").exists() {
        collect_git_tracked_files(src_dir)
    } else {
        collect_walkdir_files(src_dir, dest_dir)
    }
}

fn normalized_slash_path(rel_path: &Path) -> String {
    rel_path
        .components()
        .filter_map(|c| match c {
            Component::Normal(s) => Some(s.to_string_lossy().into_owned()),
            _ => None,
        })
        .collect::<Vec<_>>()
        .join("/")
}

fn should_copy(rel_path: &Path, include_ci: bool, include_rust: bool) -> bool {
    let slash = normalized_slash_path(rel_path);
    if slash.is_empty() {
        return false;
    }

    if slash == "cli" || slash.starts_with("cli/") {
        return false;
    }

    if TEMPLATE_ONLY_PATHS.contains(&slash.as_str()) {
        return false;
    }

    if TEMPLATE_ONLY_DIRS
        .iter()
        .any(|dir| slash == *dir || slash.starts_with(&format!("{dir}/")))
    {
        return false;
    }

    if !include_ci && (slash == ".github" || slash.starts_with(".github/")) {
        return false;
    }

    if !include_rust && (slash == "rust_core" || slash.starts_with("rust_core/")) {
        return false;
    }

    true
}

fn strip_markers(content: &str, rel_path: &Path, include_rust: bool) -> Result<String> {
    apply_markers(content, rel_path, include_rust, MarkerMode::Project)
}

/// The parts of the template's `pyproject.toml` that describe the package.
fn extract_package_metadata(content: &str, rel_path: &Path, include_rust: bool) -> Result<String> {
    let extracted = apply_markers(content, rel_path, include_rust, MarkerMode::PackageMetadata)?;
    let trimmed = extracted.trim_end();
    if trimmed.is_empty() {
        return Ok(String::new());
    }
    Ok(format!("{trimmed}\n"))
}

fn find_marker(
    line: &str,
    line_no: usize,
    file_display: &str,
) -> Result<Option<(MarkerKind, bool)>> {
    let mut found = None;
    for kind in MarkerKind::ALL {
        for (is_open, arrow) in [(true, ">>>"), (false, "<<<")] {
            if line.contains(&format!("{arrow} {}", kind.label())) {
                if found.is_some() {
                    bail!(
                        "Conflicting markers on line {} in '{}'",
                        line_no,
                        file_display
                    );
                }
                found = Some((kind, is_open));
            }
        }
    }
    Ok(found)
}

fn apply_markers(
    content: &str,
    rel_path: &Path,
    include_rust: bool,
    mode: MarkerMode,
) -> Result<String> {
    let mut stack: Vec<MarkerKind> = Vec::new();
    let mut output = String::with_capacity(content.len());
    let file_display = normalized_slash_path(rel_path);

    for (idx, line) in content.split_inclusive('\n').enumerate() {
        let line_no = idx + 1;

        match find_marker(line, line_no, &file_display)? {
            Some((kind, true)) => {
                stack.push(kind);
                continue;
            }
            Some((kind, false)) => match stack.pop() {
                Some(open) if open == kind => {
                    // Keep extracted regions apart, as they were in the file.
                    if kind == MarkerKind::PackageMetadata
                        && mode == MarkerMode::PackageMetadata
                        && !output.is_empty()
                        && !output.ends_with("\n\n")
                    {
                        output.push('\n');
                    }
                    continue;
                }
                Some(other) => bail!(
                    "Unbalanced '<<< {}' marker at {}:{} (expected '<<< {}')",
                    kind.label(),
                    file_display,
                    line_no,
                    other.label()
                ),
                None => bail!(
                    "Unbalanced '<<< {}' marker at {}:{} with no matching '>>> {}'",
                    kind.label(),
                    file_display,
                    line_no,
                    kind.label()
                ),
            },
            None => {}
        }

        let skip_template = stack.contains(&MarkerKind::TemplateOnly);
        let skip_rust = !include_rust && stack.contains(&MarkerKind::Rust);
        let skip_outside_package =
            mode == MarkerMode::PackageMetadata && !stack.contains(&MarkerKind::PackageMetadata);
        if !skip_template && !skip_rust && !skip_outside_package {
            output.push_str(line);
        }
    }

    if let Some(unclosed) = stack.last() {
        bail!(
            "Unclosed '>>> {}' marker in '{}' (missing '<<< {}')",
            unclosed.label(),
            file_display,
            unclosed.label()
        );
    }

    Ok(output)
}

fn should_substitute(rel_path: &Path) -> bool {
    let slash = normalized_slash_path(rel_path);

    if slash.starts_with("django_lightning/")
        || slash.starts_with("rust_core/")
        || slash.starts_with("tests/")
        || slash.starts_with("app/tests/")
    {
        return false;
    }

    if matches!(
        slash.as_str(),
        "pyproject.toml"
            | "uv.lock"
            | "README.md"
            | "AGENTS.md"
            | "Dockerfile"
            | "fly.toml"
            | "justfile"
            | ".env.example"
            | ".kube-linter.yaml"
            | ".gitleaks.toml"
            | ".hadolint.yaml"
            | "scripts/dev_launcher.py"
            | "scripts/bench.sh"
    ) {
        return true;
    }

    if !slash.contains('/') {
        if slash.starts_with("Caddyfile") {
            return true;
        }
        if slash.starts_with("docker-compose") && slash.ends_with(".yml") {
            return true;
        }
    }

    slash.starts_with(".agents/")
        || slash.starts_with("k8s/")
        || slash.starts_with(".github/")
        || slash.starts_with("app/")
        || slash.starts_with("config/")
}

fn replace_project_identity(input: &str, names: &ProjectNames) -> String {
    let mut out = String::with_capacity(input.len());
    let mut i = 0;

    while i < input.len() {
        let rest = &input[i..];

        if let Some(protected) = PROTECTED_URLS.iter().find(|p| rest.starts_with(*p)) {
            out.push_str(protected);
            i += protected.len();
            continue;
        }

        // The template owner's registry namespace is not the new project's.
        if rest.starts_with(TEMPLATE_IMAGE) {
            out.push_str(IMAGE_REGISTRY_PLACEHOLDER);
            out.push_str(&names.slug);
            i += TEMPLATE_IMAGE.len();
            continue;
        }

        if rest.starts_with("django-lightning") {
            out.push_str(&names.slug);
            i += "django-lightning".len();
            continue;
        }

        if rest.starts_with("Django Lightning") {
            out.push_str(&names.title);
            i += "Django Lightning".len();
            continue;
        }

        if let Some(ch) = rest.chars().next() {
            out.push(ch);
            i += ch.len_utf8();
        } else {
            break;
        }
    }

    out
}

fn patch_pyproject_no_rust(content: &str) -> String {
    if content.contains("[tool.uv]") {
        if content.contains("package = false") {
            return content.to_string();
        }
        return content.replacen("[tool.uv]\n", "[tool.uv]\npackage = false\n", 1);
    }

    let mut result = content.to_string();
    if !result.ends_with('\n') {
        result.push('\n');
    }
    if !result.ends_with("\n\n") {
        result.push('\n');
    }
    result.push_str("[tool.uv]\npackage = false\n");
    result
}

fn patch_uv_lock_no_rust(content: &str) -> String {
    let mut out = String::with_capacity(content.len());
    let mut in_dev_section = false;
    let mut skip_maturin_pkg = false;

    let lines: Vec<&str> = content.split_inclusive('\n').collect();
    let mut idx = 0;
    while idx < lines.len() {
        let line = lines[idx];
        let trimmed = line.trim();

        if trimmed == "[[package]]" {
            in_dev_section = false;
            if idx + 1 < lines.len() && lines[idx + 1].trim() == "name = \"maturin\"" {
                skip_maturin_pkg = true;
                idx += 1;
                continue;
            }
            skip_maturin_pkg = false;
        } else if skip_maturin_pkg {
            idx += 1;
            continue;
        }

        if trimmed == "[package.dev-dependencies]" || trimmed == "[package.metadata.requires-dev]" {
            in_dev_section = true;
        } else if trimmed.starts_with('[') {
            in_dev_section = false;
        }

        if in_dev_section
            && (trimmed == "{ name = \"maturin\" },"
                || trimmed.starts_with("{ name = \"maturin\","))
        {
            idx += 1;
            continue;
        }

        if trimmed == "source = { editable = \".\" }" {
            out.push_str(&line.replace(
                "source = { editable = \".\" }",
                "source = { virtual = \".\" }",
            ));
        } else {
            out.push_str(line);
        }
        idx += 1;
    }

    out
}

fn transform_text_file(
    rel_path: &Path,
    raw_text: &str,
    names: &ProjectNames,
    include_rust: bool,
) -> Result<String> {
    let stripped = strip_markers(raw_text, rel_path, include_rust)?;
    let mut transformed = if should_substitute(rel_path) {
        replace_project_identity(&stripped, names)
    } else {
        stripped
    };

    if !include_rust {
        let slash = normalized_slash_path(rel_path);
        if slash == "pyproject.toml" {
            transformed = patch_pyproject_no_rust(&transformed);
        } else if slash == "uv.lock" {
            transformed = patch_uv_lock_no_rust(&transformed);
        }
    }

    Ok(transformed)
}

#[cfg(unix)]
fn copy_permissions(src: &Path, dst: &Path) -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    let mode = fs::metadata(src)
        .with_context(|| format!("Failed to read metadata for '{}'", src.display()))?
        .permissions()
        .mode();
    let mut perms = fs::metadata(dst)
        .with_context(|| format!("Failed to read metadata for '{}'", dst.display()))?
        .permissions();
    perms.set_mode(mode);
    fs::set_permissions(dst, perms)
        .with_context(|| format!("Failed to set permissions on '{}'", dst.display()))?;
    Ok(())
}

#[cfg(not(unix))]
fn copy_permissions(_src: &Path, _dst: &Path) -> Result<()> {
    Ok(())
}

fn write_vendored_package_license(src_dir: &Path, dest_dir: &Path) -> Result<()> {
    let pkg_dir = dest_dir.join(PACKAGE_DIR);
    if !pkg_dir.is_dir() {
        return Ok(());
    }
    let target = pkg_dir.join("LICENSE");
    fs::write(&target, template_license(src_dir)?)
        .with_context(|| format!("Failed to write '{}'", target.display()))?;
    Ok(())
}

fn scaffold_from_dir(
    src_dir: &Path,
    dest_dir: &Path,
    names: &ProjectNames,
    include_ci: bool,
    include_rust: bool,
) -> Result<()> {
    for rel_path in enumerate_source_files(src_dir, dest_dir)? {
        if !should_copy(&rel_path, include_ci, include_rust) {
            continue;
        }
        if !is_safe_relative_path(&rel_path) {
            bail!("Refusing unsafe relative path '{}'", rel_path.display());
        }

        let dest_file = dest_dir.join(&rel_path);
        if !dest_file.starts_with(dest_dir) {
            bail!(
                "Refusing to write outside destination directory: '{}'",
                dest_file.display()
            );
        }

        copy_template_file(&src_dir.join(&rel_path), &dest_file, |text| {
            transform_text_file(&rel_path, text, names, include_rust)
        })?;
    }

    write_vendored_package_license(src_dir, dest_dir)?;
    Ok(())
}

fn initialize_git(dest_dir: &Path) {
    let status = Command::new("git")
        .args(["init"])
        .current_dir(dest_dir)
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null())
        .status();

    match status {
        Ok(s) if s.success() => {
            println!("  {}", "✓ Initialized fresh Git repository".green());
        }
        _ => {
            println!(
                "  {}",
                "! Could not initialize Git repository (is 'git' installed?)".yellow()
            );
        }
    }
}

fn setup_uv_env(dest_dir: &Path) -> bool {
    println!("\n{}", "⚙ Setting up Python environment with uv...".cyan());

    let sync_status = Command::new("uv")
        .arg("sync")
        .current_dir(dest_dir)
        .status();

    match sync_status {
        Ok(s) if s.success() => {
            println!(
                "  {}",
                "✓ Synced environment and dependencies with uv".green()
            );
            true
        }
        _ => {
            println!(
                "  {}",
                "! 'uv sync' failed or 'uv' was not found. Run 'uv sync' manually.".yellow()
            );
            false
        }
    }
}

fn run_generator(args: ScaffoldArgs) -> Result<()> {
    println!("{}", "⚡ create-django-bolt".bold().cyan());
    println!(
        "{}",
        "   High-Performance Django-Bolt Project Generator\n".dimmed()
    );

    let is_interactive =
        !args.yes && std::io::stdin().is_terminal() && std::io::stdout().is_terminal();

    let raw_name = match args.name {
        Some(n) => n,
        None if is_interactive => Input::<String>::new()
            .with_prompt("Project name")
            .default("my-bolt-app".into())
            .interact_text()?,
        None if args.yes => "my-bolt-app".to_string(),
        None => bail!(
            "Project name is required in non-interactive mode (pass <PROJECT_NAME> or --yes)."
        ),
    };

    let names = validate_project_name(&raw_name)?;

    let include_ci = if args.no_github_actions {
        false
    } else if args.github_actions {
        true
    } else if is_interactive {
        Confirm::new()
            .with_prompt("Include preconfigured GitHub Actions CI/CD workflows?")
            .default(true)
            .interact_opt()?
            .unwrap_or(true)
    } else {
        true
    };

    let include_rust = if args.no_rust {
        false
    } else if is_interactive {
        Confirm::new()
            .with_prompt("Include native Rust extension core (rust_core)?")
            .default(true)
            .interact_opt()?
            .unwrap_or(true)
    } else {
        true
    };

    let current_dir =
        std::env::current_dir().context("Failed to read current working directory")?;
    let dest_dir = match args.path {
        Some(p) => p,
        None => current_dir.join(&names.slug),
    };

    if !is_dir_empty(&dest_dir)? {
        bail!(
            "Destination directory '{}' already exists and is not empty!\nPlease specify a different name or path (e.g. create-django-bolt new {} -p /path/to/dir).",
            dest_dir.display(),
            names.slug
        );
    }

    println!(
        "🚀 Creating Django-Bolt project '{}' in '{}'...",
        names.slug.bold().green(),
        dest_dir.display()
    );

    let source = resolve_template_source(args.template.as_deref(), &current_dir)?;
    fs::create_dir_all(&dest_dir).with_context(|| {
        format!(
            "Failed to create destination directory '{}'",
            dest_dir.display()
        )
    })?;

    scaffold_from_dir(source.path(), &dest_dir, &names, include_ci, include_rust)?;
    drop(source);

    initialize_git(&dest_dir);

    if include_ci {
        println!(
            "  {}",
            "✓ Added GitHub Actions CI/CD workflows (.github/workflows)".green()
        );
    }

    if include_rust {
        println!(
            "  {}",
            "✓ Added Native Rust extension core (rust_core)".green()
        );
    } else {
        println!(
            "  {}",
            "ℹ Python-only project configured (rust_core excluded; pure-Python fallback active)"
                .dimmed()
        );
    }

    let setup_env = if is_interactive {
        Confirm::new()
            .with_prompt("Would you like to sync the environment with 'uv sync' now?")
            .default(true)
            .interact_opt()?
            .unwrap_or(false)
    } else {
        false
    };

    let synced = if setup_env {
        setup_uv_env(&dest_dir)
    } else {
        false
    };

    println!("\n{}", "✨ Project scaffolding complete!".bold().green());
    println!("\nNext steps:");
    let mut step = 1;
    println!("  {}. cd {}", step, dest_dir.display().to_string().bold());
    step += 1;
    println!("  {}. cp .env.example .env", step);
    step += 1;
    if !synced {
        if include_rust {
            println!(
                "  {}. uv sync   {}",
                step,
                "(first sync compiles rust_core and requires a Rust toolchain)".dimmed()
            );
        } else {
            println!("  {}. uv sync", step);
        }
        step += 1;
    }
    println!("  {}. uv run manage.py migrate", step);
    step += 1;
    println!("  {}. uv run manage.py runbolt --dev", step);
    println!();
    println!(
        "{}",
        "Before deploying to Kubernetes, set your image name in k8s/components/image/kustomization.yaml (placeholder: ghcr.io/your-org/...)."
            .dimmed()
    );

    Ok(())
}

/// Copy one template file, passing text through `transform` and binary data
/// through unchanged.
fn copy_template_file(
    src_file: &Path,
    dest_file: &Path,
    transform: impl FnOnce(&str) -> Result<String>,
) -> Result<()> {
    if let Some(parent) = dest_file.parent() {
        fs::create_dir_all(parent)
            .with_context(|| format!("Failed to create directory '{}'", parent.display()))?;
    }

    let raw_bytes =
        fs::read(src_file).with_context(|| format!("Failed to read '{}'", src_file.display()))?;
    match String::from_utf8(raw_bytes) {
        Ok(raw_text) => fs::write(dest_file, transform(&raw_text)?)
            .with_context(|| format!("Failed to write '{}'", dest_file.display()))?,
        Err(non_utf8) => fs::write(dest_file, non_utf8.into_bytes())
            .with_context(|| format!("Failed to write binary '{}'", dest_file.display()))?,
    }

    copy_permissions(src_file, dest_file)
}

fn template_license(src_dir: &Path) -> Result<String> {
    let root_license = src_dir.join("LICENSE");
    if root_license.is_file() {
        return fs::read_to_string(&root_license).with_context(|| {
            format!(
                "Failed to read template LICENSE at '{}'",
                root_license.display()
            )
        });
    }
    Ok(FALLBACK_MIT_LICENSE.to_string())
}

fn package_version(metadata: &str) -> Option<&str> {
    metadata.lines().find_map(|line| {
        line.trim()
            .strip_prefix("version = \"")
            .and_then(|rest| rest.strip_suffix('"'))
    })
}

fn vendored_readme(version: &str, include_rust: bool) -> String {
    let engine = if include_rust {
        "Installing it compiles the Rust query engine in `rust_core/`, which needs a\n\
         Rust toolchain (https://rustup.rs) on the machine or image that builds your\n\
         project. The compiled extension is `django_lightning._native`.\n"
    } else {
        "This copy has no Rust sources, so the native query helpers serve through the\n\
         Django ORM. To add the Rust engine, run `create-django-bolt adopt --force`\n\
         without `--no-rust` and reinstall.\n"
    };
    format!(
        "# django-lightning {version} (vendored)\n\
         \n\
         This directory was placed here by `create-django-bolt adopt`. It is a copy of\n\
         the `django_lightning` package that your project installs from this path, so\n\
         it is versioned and built together with your code.\n\
         \n\
         {engine}\
         \n\
         Do not edit these files by hand: an update replaces the whole directory.\n\
         \n\
         ## Updating\n\
         \n\
         ```bash\n\
         create-django-bolt adopt --force\n\
         ```\n\
         \n\
         Then reinstall the path dependency with your package manager and run\n\
         `python manage.py migrate`.\n\
         \n\
         Guide: {GUIDE_URL}\n"
    )
}

/// Write a self-contained, installable copy of the package into `staging`.
/// Returns the package version.
fn vendor_package(src_dir: &Path, staging: &Path, include_rust: bool) -> Result<String> {
    let mut package_files = 0usize;
    let mut rust_files = 0usize;

    for rel_path in enumerate_source_files(src_dir, staging)? {
        let slash = normalized_slash_path(&rel_path);
        let is_package = slash.starts_with(&format!("{PACKAGE_DIR}/"));
        let is_rust = slash.starts_with(&format!("{RUST_DIR}/"));
        if !is_package && !(include_rust && is_rust) {
            continue;
        }
        if !is_safe_relative_path(&rel_path) {
            bail!("Refusing unsafe relative path '{}'", rel_path.display());
        }

        copy_template_file(&src_dir.join(&rel_path), &staging.join(&rel_path), |text| {
            strip_markers(text, &rel_path, include_rust)
        })?;
        if is_package {
            package_files += 1;
        } else {
            rust_files += 1;
        }
    }

    if package_files == 0 {
        bail!(
            "The template at '{}' does not contain a '{}' package.",
            src_dir.display(),
            PACKAGE_DIR
        );
    }
    if include_rust && rust_files == 0 {
        bail!(
            "The template at '{}' has no '{}' sources. Pass --no-rust to adopt without the Rust engine.",
            src_dir.display(),
            RUST_DIR
        );
    }

    let pyproject_path = src_dir.join("pyproject.toml");
    let pyproject = fs::read_to_string(&pyproject_path)
        .with_context(|| format!("Failed to read '{}'", pyproject_path.display()))?;
    let mut metadata =
        extract_package_metadata(&pyproject, Path::new("pyproject.toml"), include_rust)?;
    if metadata.is_empty() {
        bail!(
            "The template's pyproject.toml has no '>>> package-metadata' section. Use a template at the same version as this binary, or update create-django-bolt."
        );
    }
    let version = package_version(&metadata)
        .context("The template's package metadata does not state a version.")?
        .to_string();
    if !include_rust {
        metadata.push('\n');
        metadata.push_str(PURE_PYTHON_BUILD_SYSTEM);
    }

    let write = |name: &str, content: String| -> Result<()> {
        let target = staging.join(name);
        fs::write(&target, content)
            .with_context(|| format!("Failed to write '{}'", target.display()))
    };
    write("pyproject.toml", metadata)?;
    write("README.md", vendored_readme(&version, include_rust))?;
    write("LICENSE", template_license(src_dir)?)?;

    Ok(version)
}

fn run_adopt(args: AdoptArgs) -> Result<()> {
    println!("{}", "⚡ create-django-bolt adopt".bold().cyan());
    println!(
        "{}",
        "   Add django-lightning to an existing Django project\n".dimmed()
    );

    let project_dir = args.project;
    if !project_dir.join("manage.py").is_file() {
        bail!(
            "No manage.py in '{}'. Run this from the root of an existing Django project (or pass its path), or use 'create-django-bolt new <name>' to start a new one.",
            project_dir.display()
        );
    }
    if project_dir.join(PACKAGE_DIR).exists() {
        bail!(
            "'{}' already has a top-level '{}' directory, which is how projects created with 'create-django-bolt new' carry the package. A second copy would be shadowed by it.",
            project_dir.display(),
            PACKAGE_DIR
        );
    }
    if !is_safe_relative_path(&args.dest) {
        bail!(
            "--dest must be a relative path inside the project (got '{}').",
            args.dest.display()
        );
    }

    let dest_dir = project_dir.join(&args.dest);
    let replacing = !is_dir_empty(&dest_dir)?;
    if replacing && !args.force {
        bail!(
            "'{}' already exists. Pass --force to replace it with the current version.",
            dest_dir.display()
        );
    }

    let is_interactive =
        !args.yes && std::io::stdin().is_terminal() && std::io::stdout().is_terminal();
    let include_rust = if args.no_rust {
        false
    } else if is_interactive {
        Confirm::new()
            .with_prompt("Include the Rust query engine? (needs a Rust toolchain to install)")
            .default(true)
            .interact_opt()?
            .unwrap_or(true)
    } else {
        true
    };

    // Unlike `new`, never treat the working directory as the template: it is the
    // user's own project.
    let source = match args.template.as_deref() {
        Some(spec) => resolve_template_source(Some(spec), &project_dir)?,
        None => TemplateSource::Cloned(clone_repo_to_temp(REPO_URL)?),
    };

    // Build the copy beside its final location and move it into place, so a
    // failure never leaves a half-written package or removes a working one.
    let parent = dest_dir
        .parent()
        .context("--dest has no parent directory")?
        .to_path_buf();
    let dest_name = dest_dir
        .file_name()
        .context("--dest has no final path component")?
        .to_string_lossy()
        .into_owned();
    fs::create_dir_all(&parent)
        .with_context(|| format!("Failed to create directory '{}'", parent.display()))?;
    let staging = parent.join(format!(".{dest_name}.adopt-{}", std::process::id()));
    if staging.exists() {
        fs::remove_dir_all(&staging)
            .with_context(|| format!("Failed to clear '{}'", staging.display()))?;
    }
    fs::create_dir(&staging)
        .with_context(|| format!("Failed to create '{}'", staging.display()))?;

    let version = match vendor_package(source.path(), &staging, include_rust) {
        Ok(version) => version,
        Err(err) => {
            let _ = fs::remove_dir_all(&staging);
            return Err(err);
        }
    };
    drop(source);

    if dest_dir.exists() {
        fs::remove_dir_all(&dest_dir)
            .with_context(|| format!("Failed to replace '{}'", dest_dir.display()))?;
    }
    fs::rename(&staging, &dest_dir)
        .with_context(|| format!("Failed to move the package into '{}'", dest_dir.display()))?;

    let package_path = format!("./{}", normalized_slash_path(&args.dest));
    println!(
        "  {}",
        format!(
            "✓ {} django-lightning {} in {}",
            if replacing { "Updated" } else { "Added" },
            version,
            package_path
        )
        .green()
    );
    if include_rust {
        println!(
            "  {}",
            "✓ Included the Rust query engine (rust_core)".green()
        );
    } else {
        println!(
            "  {}",
            "ℹ Rust engine left out; native helpers serve through the ORM".dimmed()
        );
    }

    let manager = PackageManager::detect(&project_dir);
    let python = manager.python();
    println!("\nNext steps:");
    if include_rust {
        println!(
            "  1. {}   {}",
            manager.install_command(&package_path).bold(),
            "(compiles the Rust engine; needs a Rust toolchain)".dimmed()
        );
    } else {
        println!("  1. {}", manager.install_command(&package_path).bold());
    }
    if manager == PackageManager::Pip {
        println!(
            "     {}",
            format!("and add '{package_path}' to your requirements file").dimmed()
        );
    }
    println!("  2. Add \"django_bolt\" and \"django_lightning\" to INSTALLED_APPS");
    println!("  3. {python} manage.py migrate");
    println!(
        "  4. {python} manage.py lightning_doctor   {}",
        "(readiness report)".dimmed()
    );
    println!(
        "  5. {python} manage.py lightning_init     {}",
        "(writes api.py in front of your URLconf)".dimmed()
    );
    println!("  6. {python} manage.py runbolt --dev");
    println!("\n{}", format!("Guide: {GUIDE_URL}").dimmed());

    Ok(())
}

fn main() -> Result<()> {
    let cli = Cli::parse();

    match cli.command {
        Some(Commands::New(args)) => run_generator(args),
        Some(Commands::Adopt(args)) => run_adopt(args),
        None => run_generator(cli.args),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validate_name_normalizes_valid_inputs() {
        let names = validate_project_name("  My_Acme App ").unwrap();
        assert_eq!(names.slug, "my-acme-app");
        assert_eq!(names.snake, "my_acme_app");
        assert_eq!(names.title, "My Acme App");

        let single = validate_project_name("a").unwrap();
        assert_eq!(single.slug, "a");
        assert_eq!(single.snake, "a");
        assert_eq!(single.title, "A");

        let max_len = "a".repeat(63);
        assert!(validate_project_name(&max_len).is_ok());
    }

    #[test]
    fn validate_name_rejects_hostile_and_invalid_inputs() {
        let bad = [
            "",
            "   ",
            "../../x",
            "a b;c",
            "../evil",
            "foo/bar",
            "-leading",
            "trailing-",
            "double--hyphen",
            "1starts-with-digit",
            "has$symbol",
            &"a".repeat(64),
        ];
        for input in bad {
            assert!(
                validate_project_name(input).is_err(),
                "expected '{}' to be rejected",
                input
            );
        }
    }

    #[test]
    fn validate_name_rejects_colliding_package_names() {
        for reserved in [
            "app",
            "config",
            "tests",
            "django-lightning",
            "django_lightning",
            "Django Lightning",
            "django",
            "test",
        ] {
            assert!(
                validate_project_name(reserved).is_err(),
                "expected reserved name '{}' to be rejected",
                reserved
            );
        }
    }

    #[test]
    fn marker_stripping_handles_template_only_and_rust_modes() {
        let input = "\
keep-1
# >>> template-only
secret-template-line
# <<< template-only
# >>> rust
rust-line-1
rust-line-2
# <<< rust
keep-2
";
        let path = Path::new("pyproject.toml");

        let with_rust = strip_markers(input, path, true).unwrap();
        assert_eq!(with_rust, "keep-1\nrust-line-1\nrust-line-2\nkeep-2\n");

        let no_rust = strip_markers(input, path, false).unwrap();
        assert_eq!(no_rust, "keep-1\nkeep-2\n");
    }

    #[test]
    fn package_metadata_markers_are_transparent_to_projects_and_select_for_adopt() {
        let input = "\
# >>> package-metadata
[project]
version = \"2.3.4\"
# <<< package-metadata
starter = []
# >>> package-metadata
# >>> rust
[build-system]
# <<< rust
# >>> template-only
release-only
# <<< template-only
# <<< package-metadata
[tool.pytest]
";
        let path = Path::new("pyproject.toml");

        // A new project keeps everything except template-only content.
        assert_eq!(
            strip_markers(input, path, true).unwrap(),
            "[project]\nversion = \"2.3.4\"\nstarter = []\n[build-system]\n[tool.pytest]\n"
        );

        // Adoption takes only the marked regions, still honouring the other markers.
        let with_rust = extract_package_metadata(input, path, true).unwrap();
        assert_eq!(
            with_rust,
            "[project]\nversion = \"2.3.4\"\n\n[build-system]\n"
        );
        let no_rust = extract_package_metadata(input, path, false).unwrap();
        assert_eq!(no_rust, "[project]\nversion = \"2.3.4\"\n");

        assert_eq!(package_version(&with_rust), Some("2.3.4"));
        assert_eq!(
            extract_package_metadata("[project]\n", path, true).unwrap(),
            ""
        );
    }

    #[test]
    fn package_manager_is_detected_from_project_files() {
        let dir = TempDir::new("create-django-bolt-test-pm").unwrap();
        assert_eq!(PackageManager::detect(dir.path()), PackageManager::Pip);

        fs::write(dir.path().join("Pipfile"), "").unwrap();
        assert_eq!(PackageManager::detect(dir.path()), PackageManager::Pipenv);

        fs::write(
            dir.path().join("pyproject.toml"),
            "[tool.poetry]\nname = \"x\"\n",
        )
        .unwrap();
        assert_eq!(PackageManager::detect(dir.path()), PackageManager::Poetry);

        fs::write(dir.path().join("uv.lock"), "").unwrap();
        assert_eq!(PackageManager::detect(dir.path()), PackageManager::Uv);
        assert_eq!(
            PackageManager::Uv.install_command("./vendor/django-lightning"),
            "uv add ./vendor/django-lightning"
        );
    }

    #[test]
    fn marker_stripping_errors_on_unbalanced_markers_with_filename() {
        let unclosed = "line1\n# >>> rust\nline2\n";
        let err = strip_markers(unclosed, Path::new("Dockerfile"), false).unwrap_err();
        assert!(err.to_string().contains("Dockerfile"));

        let extra_close = "line1\n# <<< template-only\n";
        let err = strip_markers(extra_close, Path::new("justfile"), true).unwrap_err();
        assert!(err.to_string().contains("justfile"));

        let mismatched = "# >>> rust\n# <<< template-only\n";
        let err = strip_markers(mismatched, Path::new("ci.yml"), true).unwrap_err();
        assert!(err.to_string().contains("ci.yml"));
    }

    #[test]
    fn identity_substitution_preserves_protected_tokens_and_urls() {
        let names = validate_project_name("acme-api").unwrap();
        let sample = "\
name = \"django-lightning\"
title = \"Django Lightning API\"
import django_lightning
from django_lightning.checks import E001
src = \"https://github.com/bmartel/django-lightning.git\"
raw = \"https://raw.githubusercontent.com/bmartel/django-lightning/main/scripts/install-cli.sh\"
image = \"ghcr.io/bmartel/django-lightning:1.4.1\"
mcp = \"django-lightning-mcp\"
";
        let out = replace_project_identity(sample, &names);
        assert!(out.contains("name = \"acme-api\""));
        assert!(out.contains("title = \"Acme Api API\""));
        assert!(out.contains("import django_lightning"));
        assert!(out.contains("from django_lightning.checks import E001"));
        assert!(out.contains("https://github.com/bmartel/django-lightning.git"));
        assert!(out.contains(
            "https://raw.githubusercontent.com/bmartel/django-lightning/main/scripts/install-cli.sh"
        ));
        assert!(out.contains("image = \"ghcr.io/your-org/acme-api:1.4.1\""));
        assert!(!out.contains("ghcr.io/bmartel"));
        assert!(out.contains("mcp = \"acme-api-mcp\""));
    }

    #[test]
    fn never_touch_paths_are_not_substituted() {
        assert!(!should_substitute(Path::new("django_lightning/mcp.py")));
        assert!(!should_substitute(Path::new(
            "rust_core/crates/db_engine/src/pool.rs"
        )));
        assert!(!should_substitute(Path::new("tests/test_pkg.py")));
        assert!(!should_substitute(Path::new("app/tests/test_mcp.py")));

        assert!(should_substitute(Path::new("pyproject.toml")));
        assert!(should_substitute(Path::new("uv.lock")));
        assert!(should_substitute(Path::new("app/api.py")));
        assert!(should_substitute(Path::new("config/settings.py")));
        assert!(should_substitute(Path::new("docker-compose.prod.yml")));
        assert!(should_substitute(Path::new("Caddyfile.prod")));
        assert!(should_substitute(Path::new("k8s/deployment.yaml")));
        assert!(should_substitute(Path::new(".github/workflows/ci.yml")));
        assert!(should_substitute(Path::new(
            ".agents/skills/django-bolt-core/SKILL.md"
        )));
    }

    #[test]
    fn patch_pyproject_and_uv_lock_for_no_rust() {
        let pyproject = "[project]\nname = \"acme-api\"\n";
        let patched_pyproject = patch_pyproject_no_rust(pyproject);
        assert!(patched_pyproject.ends_with("\n[tool.uv]\npackage = false\n"));

        let lock = "\
[[package]]
name = \"acme-api\"
version = \"1.4.1\"
source = { editable = \".\" }

[package.dev-dependencies]
dev = [
    { name = \"acme-api\", extra = [\"starter\"] },
    { name = \"maturin\" },
    { name = \"pytest\" },
]

[package.metadata.requires-dev]
dev = [
    { name = \"acme-api\", extras = [\"starter\"] },
    { name = \"maturin\", specifier = \">=1.16.0\" },
    { name = \"pytest\", specifier = \">=9.2.0\" },
]

[[package]]
name = \"maturin\"
version = \"1.16.0\"
source = { registry = \"https://pypi.org/simple\" }

[[package]]
name = \"pytest\"
version = \"9.2.0\"
";
        let patched_lock = patch_uv_lock_no_rust(lock);
        assert!(patched_lock.contains("source = { virtual = \".\" }"));
        assert!(!patched_lock.contains("maturin"));
        assert!(patched_lock.contains("name = \"pytest\""));
    }

    #[test]
    fn scaffold_from_dir_respects_exclusions_markers_and_license() {
        let root = TempDir::new("cli-unit-fixture").unwrap();
        let src = root.path().join("src");
        let dst = root.path().join("dst");
        fs::create_dir_all(src.join("cli/src")).unwrap();
        fs::create_dir_all(src.join("django_lightning")).unwrap();
        fs::create_dir_all(src.join("rust_core")).unwrap();
        fs::create_dir_all(src.join("app/tests")).unwrap();
        fs::create_dir_all(src.join("config")).unwrap();
        fs::create_dir_all(src.join(".github/workflows")).unwrap();
        fs::create_dir_all(src.join("scripts")).unwrap();
        fs::create_dir_all(src.join("target")).unwrap();

        fs::write(
            src.join("LICENSE"),
            "MIT License\nCopyright (c) 2026 Brandon Martel\n",
        )
        .unwrap();
        fs::write(src.join("CHANGELOG.md"), "changelog").unwrap();
        fs::write(src.join("SECURITY.md"), "security").unwrap();
        fs::write(src.join("cli/src/main.rs"), "cli").unwrap();
        fs::write(src.join("scripts/install-cli.sh"), "install").unwrap();
        fs::write(src.join("scripts/install-cli.ps1"), "install").unwrap();
        fs::write(src.join(".github/workflows/release.yml"), "release").unwrap();
        fs::write(src.join(".github/workflows/semantic-release.yml"), "semrel").unwrap();
        fs::write(
            src.join(".github/workflows/ci.yml"),
            "name: django-lightning\n",
        )
        .unwrap();
        fs::write(src.join(".env"), "SECRET_KEY=local").unwrap();
        fs::write(src.join("target/artifact.so"), "binary").unwrap();
        fs::write(src.join("rust_core/lib.rs"), "pub fn x() {}").unwrap();
        fs::write(
            src.join("django_lightning/__init__.py"),
            "NAME = 'django-lightning'\n",
        )
        .unwrap();
        fs::write(
            src.join("app/tests/test_mcp.py"),
            "assert name == 'django-lightning-mcp'\n",
        )
        .unwrap();
        fs::write(
            src.join("config/settings.py"),
            "INSTALLED_APPS = ['django_lightning']\nTITLE = 'Django Lightning'\n",
        )
        .unwrap();
        fs::write(
            src.join("pyproject.toml"),
            "[project]\nname = \"django-lightning\"\n# >>> rust\n[build-system]\n# <<< rust\n# >>> template-only\n[tool.semantic_release]\n# <<< template-only\n",
        )
        .unwrap();

        fs::create_dir_all(&dst).unwrap();
        let names = validate_project_name("acme-api").unwrap();
        scaffold_from_dir(&src, &dst, &names, true, false).unwrap();

        assert!(!dst.join("cli").exists());
        assert!(!dst.join("CHANGELOG.md").exists());
        assert!(!dst.join("SECURITY.md").exists());
        assert!(!dst.join("LICENSE").exists());
        assert!(!dst.join(".env").exists());
        assert!(!dst.join("target").exists());
        assert!(!dst.join("rust_core").exists());
        assert!(!dst.join("scripts/install-cli.sh").exists());
        assert!(!dst.join("scripts/install-cli.ps1").exists());
        assert!(!dst.join(".github/workflows/release.yml").exists());
        assert!(!dst.join(".github/workflows/semantic-release.yml").exists());

        assert!(dst.join(".github/workflows/ci.yml").exists());
        assert!(dst.join("django_lightning/LICENSE").is_file());
        assert_eq!(
            fs::read_to_string(dst.join("django_lightning/__init__.py")).unwrap(),
            "NAME = 'django-lightning'\n"
        );
        assert_eq!(
            fs::read_to_string(dst.join("app/tests/test_mcp.py")).unwrap(),
            "assert name == 'django-lightning-mcp'\n"
        );
        let settings = fs::read_to_string(dst.join("config/settings.py")).unwrap();
        assert!(settings.contains("'django_lightning'"));
        assert!(settings.contains("'Acme Api'"));

        let pyproject = fs::read_to_string(dst.join("pyproject.toml")).unwrap();
        assert!(pyproject.contains("name = \"acme-api\""));
        assert!(!pyproject.contains("[build-system]"));
        assert!(!pyproject.contains("semantic_release"));
        assert!(pyproject.contains("[tool.uv]\npackage = false\n"));
    }
}
