//! Schema-less query engine behind `django_lightning._native`.
//!
//! The Django ORM compiles a queryset to SQL and parameters; this crate executes
//! that SQL on its own connection pool and writes the result set straight into a
//! JSON byte buffer. No model structs are generated or compiled per project: the
//! caller describes the output columns (name and kind) at call time, so any
//! queryset over any model works without a code-generation or rebuild step.
//!
//! All user-controlled values travel as bind parameters. The SQL text itself only
//! ever comes from Django's SQL compiler or from identifiers quoted by Django.

mod error;
mod json;
mod numeric;
mod params;
mod pg;
mod pool;
mod query;
mod sql;
mod sqlite;
mod temporal;

pub use error::EngineError;
pub use params::Param;
pub use pool::{
    Backend, DbPool, PoolConfig, PoolStats, close_all, configure, get_pool, pool_stats,
};
pub use query::{Column, Kind, QueryOutput, QuerySpec, Shape, execute};
