//! Process-wide connection pools, one per database URL.

use std::collections::HashMap;
use std::str::FromStr;
use std::sync::{OnceLock, RwLock};
use std::time::Duration;

use sqlx::postgres::{PgConnectOptions, PgPool, PgPoolOptions};
use sqlx::sqlite::{SqliteConnectOptions, SqlitePool, SqlitePoolOptions};

use crate::error::EngineError;

/// Which database a pool talks to.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Backend {
    Postgres,
    Sqlite,
}

impl Backend {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Postgres => "postgres",
            Self::Sqlite => "sqlite",
        }
    }

    /// Pick the backend from the URL scheme.
    pub fn from_url(url: &str) -> Result<Self, EngineError> {
        if url.starts_with("postgres://") || url.starts_with("postgresql://") {
            Ok(Self::Postgres)
        } else if url.starts_with("sqlite:") {
            Ok(Self::Sqlite)
        } else {
            Err(EngineError::unsupported(
                "only postgres:// and sqlite: database URLs are supported",
            ))
        }
    }
}

/// Backend-agnostic handle to a pooled database.
#[derive(Debug, Clone)]
pub enum DbPool {
    Postgres(PgPool),
    Sqlite(SqlitePool),
}

impl DbPool {
    pub fn backend(&self) -> Backend {
        match self {
            Self::Postgres(_) => Backend::Postgres,
            Self::Sqlite(_) => Backend::Sqlite,
        }
    }
}

/// Pool sizing and timeouts.
///
/// The defaults are deliberately small. This pool exists alongside Django's own
/// connections, and every server process gets its own copy, so a per-core default
/// would multiply into hundreds of connections on a large host and exhaust
/// PostgreSQL's `max_connections`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PoolConfig {
    pub max_connections: u32,
    pub min_connections: u32,
    pub acquire_timeout: Duration,
    pub idle_timeout: Option<Duration>,
    pub max_lifetime: Option<Duration>,
    /// Server-side `statement_timeout` (PostgreSQL). Sent as a startup option, which
    /// some poolers reject, so it is opt-in.
    pub statement_timeout: Option<Duration>,
    /// Prepared statements cached per connection. Set to 0 behind a transaction-mode
    /// pooler that does not track prepared statements.
    pub statement_cache_capacity: usize,
    pub application_name: String,
}

impl Default for PoolConfig {
    fn default() -> Self {
        Self {
            max_connections: 8,
            min_connections: 0,
            acquire_timeout: Duration::from_secs(5),
            idle_timeout: Some(Duration::from_secs(300)),
            max_lifetime: Some(Duration::from_secs(1800)),
            statement_timeout: None,
            statement_cache_capacity: 256,
            application_name: "django-lightning".to_string(),
        }
    }
}

/// Point-in-time pool occupancy, for health checks and metrics.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PoolStats {
    pub backend: Backend,
    pub size: u32,
    pub idle: usize,
    pub max_connections: u32,
}

struct Registry {
    pools: HashMap<String, DbPool>,
    configs: HashMap<String, PoolConfig>,
}

fn registry() -> &'static RwLock<Registry> {
    static REGISTRY: OnceLock<RwLock<Registry>> = OnceLock::new();
    REGISTRY.get_or_init(|| {
        RwLock::new(Registry {
            pools: HashMap::new(),
            configs: HashMap::new(),
        })
    })
}

fn poisoned<T>(_: T) -> EngineError {
    EngineError::Pool("pool registry lock was poisoned by a panic".to_string())
}

/// Set the configuration used when the pool for `url` is first created.
///
/// Returns `false` (and changes nothing) if that pool already exists: a live pool
/// keeps the settings it was built with.
pub fn configure(url: &str, config: PoolConfig) -> Result<bool, EngineError> {
    let mut reg = registry().write().map_err(poisoned)?;
    if reg.pools.contains_key(url) {
        return Ok(false);
    }
    reg.configs.insert(url.to_string(), config);
    Ok(true)
}

fn build_pool(url: &str, config: &PoolConfig) -> Result<DbPool, EngineError> {
    match Backend::from_url(url)? {
        Backend::Postgres => {
            let mut options = PgConnectOptions::from_str(url)
                .map_err(|e| EngineError::Pool(format!("invalid database URL: {e}")))?
                .application_name(&config.application_name)
                .statement_cache_capacity(config.statement_cache_capacity);
            if let Some(timeout) = config.statement_timeout {
                options = options.options([("statement_timeout", timeout.as_millis().to_string())]);
            }
            let pool = PgPoolOptions::new()
                .max_connections(config.max_connections)
                .min_connections(config.min_connections)
                .acquire_timeout(config.acquire_timeout)
                .idle_timeout(config.idle_timeout)
                .max_lifetime(config.max_lifetime)
                .connect_lazy_with(options);
            Ok(DbPool::Postgres(pool))
        }
        Backend::Sqlite => {
            // This engine only ever reads, so open the file read-only and never
            // create it: a typo in the path must fail, not produce an empty database.
            let options = SqliteConnectOptions::from_str(url)
                .map_err(|e| EngineError::Pool(format!("invalid database URL: {e}")))?
                .read_only(true)
                .create_if_missing(false)
                .busy_timeout(config.acquire_timeout)
                .statement_cache_capacity(config.statement_cache_capacity);
            let pool = SqlitePoolOptions::new()
                // Each SQLite connection owns a worker thread; a few readers is plenty.
                .max_connections(config.max_connections.min(4))
                .min_connections(0)
                .acquire_timeout(config.acquire_timeout)
                .idle_timeout(config.idle_timeout)
                .max_lifetime(config.max_lifetime)
                .connect_lazy_with(options);
            Ok(DbPool::Sqlite(pool))
        }
    }
}

/// Return the pool for `url`, creating it on first use.
///
/// Creation is lazy and synchronous: no connection is opened until the first
/// query, so there is no window in which two callers race to connect. Must be
/// called from within the Tokio runtime that will drive the queries.
pub fn get_pool(url: &str) -> Result<DbPool, EngineError> {
    if let Some(pool) = registry().read().map_err(poisoned)?.pools.get(url) {
        return Ok(pool.clone());
    }

    let mut reg = registry().write().map_err(poisoned)?;
    if let Some(pool) = reg.pools.get(url) {
        return Ok(pool.clone());
    }
    let config = reg.configs.get(url).cloned().unwrap_or_default();
    let pool = build_pool(url, &config)?;
    reg.pools.insert(url.to_string(), pool.clone());
    reg.configs.insert(url.to_string(), config);
    Ok(pool)
}

/// Occupancy of every live pool. URLs are deliberately not included: they
/// contain credentials.
pub fn pool_stats() -> Result<Vec<PoolStats>, EngineError> {
    let reg = registry().read().map_err(poisoned)?;
    Ok(reg
        .pools
        .iter()
        .map(|(url, pool)| {
            let max_connections = reg
                .configs
                .get(url)
                .map_or(0, |config| config.max_connections);
            match pool {
                DbPool::Postgres(p) => PoolStats {
                    backend: Backend::Postgres,
                    size: p.size(),
                    idle: p.num_idle(),
                    max_connections,
                },
                DbPool::Sqlite(p) => PoolStats {
                    backend: Backend::Sqlite,
                    size: p.size(),
                    idle: p.num_idle(),
                    max_connections: max_connections.min(4),
                },
            }
        })
        .collect())
}

/// Close every pool and forget it. Used on shutdown and between test databases.
pub async fn close_all() -> Result<(), EngineError> {
    let pools: Vec<DbPool> = {
        let mut reg = registry().write().map_err(poisoned)?;
        reg.pools.drain().map(|(_, pool)| pool).collect()
    };
    for pool in pools {
        match pool {
            DbPool::Postgres(p) => p.close().await,
            DbPool::Sqlite(p) => p.close().await,
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_backend_from_scheme() {
        assert_eq!(
            Backend::from_url("postgres://u@h/db").expect("pg"),
            Backend::Postgres
        );
        assert_eq!(
            Backend::from_url("postgresql://u@h/db").expect("pg"),
            Backend::Postgres
        );
        assert_eq!(
            Backend::from_url("sqlite:///tmp/x.db").expect("sqlite"),
            Backend::Sqlite
        );
        assert!(Backend::from_url("mysql://u@h/db").is_err());
        assert!(Backend::from_url("/tmp/x.db").is_err());
    }

    #[test]
    fn default_pool_is_small() {
        let config = PoolConfig::default();
        assert!(config.max_connections <= 16);
        assert_eq!(config.min_connections, 0);
        assert!(config.statement_timeout.is_none());
    }
}
