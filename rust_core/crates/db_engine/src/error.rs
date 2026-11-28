use std::fmt;

/// Errors surfaced by the engine.
///
/// `Unsupported` is the contract with the Python layer: it means "this query or
/// column type cannot be served natively", and the caller is expected to run the
/// same queryset through the regular ORM path instead of failing the request.
#[derive(Debug)]
pub enum EngineError {
    Unsupported(String),
    Database {
        message: String,
        code: Option<String>,
    },
    Pool(String),
    Decode(String),
    Timeout(String),
}

impl EngineError {
    pub fn unsupported(msg: impl Into<String>) -> Self {
        Self::Unsupported(msg.into())
    }

    pub fn decode(msg: impl Into<String>) -> Self {
        Self::Decode(msg.into())
    }

    /// SQLSTATE code reported by the database, when there is one.
    pub fn code(&self) -> Option<&str> {
        match self {
            Self::Database { code, .. } => code.as_deref(),
            _ => None,
        }
    }
}

impl fmt::Display for EngineError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unsupported(m) => write!(f, "unsupported by the native engine: {m}"),
            Self::Database { message, code } => match code {
                Some(code) => write!(f, "database error [{code}]: {message}"),
                None => write!(f, "database error: {message}"),
            },
            Self::Pool(m) => write!(f, "connection pool error: {m}"),
            Self::Decode(m) => write!(f, "result decoding error: {m}"),
            Self::Timeout(m) => write!(f, "query timed out: {m}"),
        }
    }
}

impl std::error::Error for EngineError {}

impl From<sqlx::Error> for EngineError {
    fn from(err: sqlx::Error) -> Self {
        match err {
            sqlx::Error::Database(db) => Self::Database {
                message: db.message().to_string(),
                code: db.code().map(|c| c.into_owned()),
            },
            sqlx::Error::PoolTimedOut => {
                Self::Pool("timed out waiting for a free connection".to_string())
            }
            sqlx::Error::PoolClosed => Self::Pool("connection pool is closed".to_string()),
            sqlx::Error::Io(e) => Self::Pool(format!("i/o error: {e}")),
            sqlx::Error::Tls(e) => Self::Pool(format!("tls error: {e}")),
            sqlx::Error::Configuration(e) => Self::Pool(format!("invalid configuration: {e}")),
            sqlx::Error::ColumnDecode { index, source } => {
                Self::Decode(format!("column {index}: {source}"))
            }
            sqlx::Error::Decode(e) => Self::Decode(e.to_string()),
            other => Self::Pool(other.to_string()),
        }
    }
}
