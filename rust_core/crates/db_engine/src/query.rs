//! Query execution and result-set-to-JSON assembly.

use std::time::Duration;

use sqlx::postgres::PgRow;
use sqlx::sqlite::SqliteRow;
use sqlx::{AssertSqlSafe, Row};

use crate::error::EngineError;
use crate::json;
use crate::params::{Param, pg_arguments, sqlite_arguments};
use crate::pool::DbPool;
use crate::sql::{Placeholder, rewrite_placeholders};
use crate::{pg, sqlite};

/// How a result column should be rendered in JSON.
///
/// PostgreSQL reports exact column types, so there the kind only disambiguates
/// (e.g. an aggregate returned as `numeric` but declared as an integer). SQLite has
/// no column types for expressions and stores booleans, dates and JSON as integers
/// or text, so there the kind is what makes the output faithful.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Auto,
    Bool,
    Int,
    Float,
    Str,
    /// Exact decimal rendered as a JSON string. `scale` is the number of decimal
    /// places declared on the Django field, when known.
    Decimal {
        scale: Option<u8>,
    },
    DateTime,
    Date,
    Time,
    Uuid,
    Json,
    Bytes,
}

impl Kind {
    /// Parse the kind name used across the FFI boundary.
    pub fn parse(name: &str, scale: Option<u8>) -> Result<Self, EngineError> {
        Ok(match name {
            "auto" => Self::Auto,
            "bool" => Self::Bool,
            "int" => Self::Int,
            "float" => Self::Float,
            "str" => Self::Str,
            "decimal" => Self::Decimal { scale },
            "datetime" => Self::DateTime,
            "date" => Self::Date,
            "time" => Self::Time,
            "uuid" => Self::Uuid,
            "json" => Self::Json,
            "bytes" => Self::Bytes,
            other => {
                return Err(EngineError::unsupported(format!(
                    "unknown column kind '{other}'"
                )));
            }
        })
    }
}

/// One output column: its pre-encoded JSON key and how to render its values.
#[derive(Debug, Clone)]
pub struct Column {
    key: Vec<u8>,
    pub kind: Kind,
}

impl Column {
    pub fn new(name: &str, kind: Kind) -> Self {
        Self {
            key: json::encode_key(name),
            kind,
        }
    }
}

/// Shape of the JSON document produced for a result set.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Shape {
    /// A JSON array with one object per row.
    Many,
    /// The first row as a JSON object, or `null` when there are no rows.
    One,
}

/// Everything needed to run one query.
#[derive(Debug, Clone)]
pub struct QuerySpec {
    /// SQL with Django-style `%s` placeholders.
    pub sql: String,
    pub params: Vec<Param>,
    pub columns: Vec<Column>,
    pub shape: Shape,
    /// Column whose value in the last row is returned separately, for keyset cursors.
    pub cursor_column: Option<usize>,
    /// Whether zone-less timestamps stored by SQLite are UTC instants.
    pub utc: bool,
    /// Keep the prepared statement cached on the connection.
    pub persistent: bool,
    /// Client-side deadline covering pool acquisition, execution and fetch.
    pub timeout: Option<Duration>,
}

/// The encoded result of a query.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct QueryOutput {
    pub json: Vec<u8>,
    pub rows: usize,
    /// JSON encoding of the cursor column in the last row, if one was requested.
    pub cursor: Option<Vec<u8>>,
}

trait JsonRow {
    fn column_count(&self) -> usize;
    fn write_column(
        &self,
        buf: &mut Vec<u8>,
        index: usize,
        column: &Column,
        utc: bool,
    ) -> Result<(), EngineError>;
}

impl JsonRow for PgRow {
    fn column_count(&self) -> usize {
        self.len()
    }

    fn write_column(
        &self,
        buf: &mut Vec<u8>,
        index: usize,
        column: &Column,
        _utc: bool,
    ) -> Result<(), EngineError> {
        pg::write_column(buf, self, index, column.kind)
    }
}

impl JsonRow for SqliteRow {
    fn column_count(&self) -> usize {
        self.len()
    }

    fn write_column(
        &self,
        buf: &mut Vec<u8>,
        index: usize,
        column: &Column,
        utc: bool,
    ) -> Result<(), EngineError> {
        sqlite::write_column(buf, self, index, column.kind, utc)
    }
}

fn write_row<R: JsonRow>(
    buf: &mut Vec<u8>,
    row: &R,
    spec: &QuerySpec,
    cursor: Option<&mut Option<Vec<u8>>>,
) -> Result<(), EngineError> {
    if row.column_count() != spec.columns.len() {
        return Err(EngineError::decode(format!(
            "query returned {} columns but {} were declared",
            row.column_count(),
            spec.columns.len()
        )));
    }
    let mut cursor_span = None;
    buf.push(b'{');
    for (index, column) in spec.columns.iter().enumerate() {
        if index > 0 {
            buf.push(b',');
        }
        buf.extend_from_slice(&column.key);
        let start = buf.len();
        row.write_column(buf, index, column, spec.utc)?;
        if spec.cursor_column == Some(index) {
            cursor_span = Some(start..buf.len());
        }
    }
    buf.push(b'}');
    if let (Some(slot), Some(span)) = (cursor, cursor_span) {
        *slot = Some(buf[span].to_vec());
    }
    Ok(())
}

fn encode_rows<R: JsonRow>(rows: &[R], spec: &QuerySpec) -> Result<QueryOutput, EngineError> {
    let mut cursor = None;
    match spec.shape {
        Shape::Many => {
            let mut buf = Vec::with_capacity(2 + rows.len() * spec.columns.len() * 24);
            buf.push(b'[');
            let last = rows.len().saturating_sub(1);
            for (index, row) in rows.iter().enumerate() {
                if index > 0 {
                    buf.push(b',');
                }
                let slot = (index == last).then_some(&mut cursor);
                write_row(&mut buf, row, spec, slot)?;
            }
            buf.push(b']');
            Ok(QueryOutput {
                json: buf,
                rows: rows.len(),
                cursor,
            })
        }
        Shape::One => match rows.first() {
            Some(row) => {
                let mut buf = Vec::with_capacity(spec.columns.len() * 24);
                write_row(&mut buf, row, spec, Some(&mut cursor))?;
                Ok(QueryOutput {
                    json: buf,
                    rows: 1,
                    cursor,
                })
            }
            None => Ok(QueryOutput {
                json: b"null".to_vec(),
                rows: 0,
                cursor: None,
            }),
        },
    }
}

fn check_param_count(found: usize, spec: &QuerySpec) -> Result<(), EngineError> {
    if found == spec.params.len() {
        Ok(())
    } else {
        Err(EngineError::unsupported(format!(
            "SQL has {found} placeholders but {} parameters were supplied",
            spec.params.len()
        )))
    }
}

async fn run(pool: &DbPool, spec: &QuerySpec) -> Result<QueryOutput, EngineError> {
    match pool {
        DbPool::Postgres(pool) => {
            let (sql, found) = rewrite_placeholders(&spec.sql, Placeholder::Numbered)?;
            check_param_count(found, spec)?;
            let rows = sqlx::query_with(AssertSqlSafe(sql), pg_arguments(&spec.params)?)
                .persistent(spec.persistent)
                .fetch_all(pool)
                .await?;
            encode_rows(&rows, spec)
        }
        DbPool::Sqlite(pool) => {
            let (sql, found) = rewrite_placeholders(&spec.sql, Placeholder::Question)?;
            check_param_count(found, spec)?;
            let rows = sqlx::query_with(AssertSqlSafe(sql), sqlite_arguments(&spec.params)?)
                .persistent(spec.persistent)
                .fetch_all(pool)
                .await?;
            encode_rows(&rows, spec)
        }
    }
}

/// Execute `spec` on `pool` and encode the result set as JSON.
pub async fn execute(pool: &DbPool, spec: &QuerySpec) -> Result<QueryOutput, EngineError> {
    match spec.timeout {
        Some(limit) => tokio::time::timeout(limit, run(pool, spec))
            .await
            .unwrap_or_else(|_| {
                Err(EngineError::Timeout(format!(
                    "no result within {} ms",
                    limit.as_millis()
                )))
            }),
        None => run(pool, spec).await,
    }
}
