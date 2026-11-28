//! Bind parameters and their per-backend encoding.

use sqlx::encode::IsNull;
use sqlx::error::BoxDynError;
use sqlx::postgres::types::Oid;
use sqlx::postgres::{PgArgumentBuffer, PgArguments, PgTypeInfo};
use sqlx::sqlite::SqliteArguments;
use sqlx::{Arguments, Postgres};

use crate::error::EngineError;
use crate::numeric;
use crate::temporal::{PG_EPOCH_UNIX_DAYS, PG_EPOCH_UNIX_MICROS};

/// A bind parameter, already normalized by the caller into a backend-neutral form.
#[derive(Debug, Clone, PartialEq)]
pub enum Param {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Text(String),
    Bytes(Vec<u8>),
    /// Absolute instant: microseconds since 1970-01-01T00:00:00Z.
    TimestampTz(i64),
    /// Wall-clock timestamp without a zone: microseconds since 1970-01-01T00:00:00.
    Timestamp(i64),
    /// Days since 1970-01-01.
    Date(i32),
    /// Microseconds since midnight.
    Time(i64),
    Uuid([u8; 16]),
    /// Plain decimal text, e.g. `-12.50`.
    Numeric(String),
    /// Serialized JSON document.
    Json(String),
    IntArray(Vec<i64>),
    TextArray(Vec<String>),
}

mod oid {
    pub const UNSPECIFIED: u32 = 0;
    pub const BOOL: u32 = 16;
    pub const BYTEA: u32 = 17;
    pub const INT8: u32 = 20;
    pub const INT4: u32 = 23;
    pub const TEXT: u32 = 25;
    pub const FLOAT8: u32 = 701;
    pub const TEXT_ARRAY: u32 = 1009;
    pub const INT8_ARRAY: u32 = 1016;
    pub const DATE: u32 = 1082;
    pub const TIME: u32 = 1083;
    pub const TIMESTAMP: u32 = 1114;
    pub const TIMESTAMPTZ: u32 = 1184;
    pub const NUMERIC: u32 = 1700;
    pub const UUID: u32 = 2950;
    pub const JSONB: u32 = 3802;
}

/// A parameter pre-encoded in PostgreSQL's binary format with an explicit type OID.
///
/// Encoding here (rather than through sqlx's per-type impls) keeps the engine free
/// of date-time/decimal/uuid crates and lets strings be sent with an unspecified
/// type. Leaving the type unspecified makes the server infer it from context, the
/// same way it does for a psycopg string literal, which keeps comparisons against
/// `citext`, enum and domain columns behaving exactly as they do under the ORM.
struct PgRaw {
    oid: u32,
    bytes: Option<Vec<u8>>,
}

impl sqlx::Type<Postgres> for PgRaw {
    fn type_info() -> PgTypeInfo {
        PgTypeInfo::with_oid(Oid(oid::UNSPECIFIED))
    }
}

impl<'q> sqlx::Encode<'q, Postgres> for PgRaw {
    fn encode_by_ref(&self, buf: &mut PgArgumentBuffer) -> Result<IsNull, BoxDynError> {
        match &self.bytes {
            Some(bytes) => {
                buf.extend_from_slice(bytes);
                Ok(IsNull::No)
            }
            None => Ok(IsNull::Yes),
        }
    }

    fn produces(&self) -> Option<PgTypeInfo> {
        Some(PgTypeInfo::with_oid(Oid(self.oid)))
    }

    fn size_hint(&self) -> usize {
        self.bytes.as_ref().map_or(0, Vec::len)
    }
}

fn pg_array(element_oid: u32, elements: impl ExactSizeIterator<Item = Vec<u8>>) -> Vec<u8> {
    let len = elements.len() as i32;
    let mut out = Vec::with_capacity(20 + elements.len() * 12);
    out.extend_from_slice(&1i32.to_be_bytes()); // one dimension
    out.extend_from_slice(&0i32.to_be_bytes()); // no NULL elements
    out.extend_from_slice(&element_oid.to_be_bytes());
    out.extend_from_slice(&len.to_be_bytes());
    out.extend_from_slice(&1i32.to_be_bytes()); // lower bound
    for element in elements {
        out.extend_from_slice(&(element.len() as i32).to_be_bytes());
        out.extend_from_slice(&element);
    }
    out
}

fn pg_encode(param: &Param) -> Result<PgRaw, EngineError> {
    let (oid, bytes) = match param {
        Param::Null => {
            return Ok(PgRaw {
                oid: oid::UNSPECIFIED,
                bytes: None,
            });
        }
        Param::Bool(v) => (oid::BOOL, vec![u8::from(*v)]),
        // Match the width the Python driver would pick, so integer parameters keep
        // resolving the same operators and function overloads as under the ORM.
        Param::Int(v) => match i32::try_from(*v) {
            Ok(small) => (oid::INT4, small.to_be_bytes().to_vec()),
            Err(_) => (oid::INT8, v.to_be_bytes().to_vec()),
        },
        Param::Float(v) => (oid::FLOAT8, v.to_be_bytes().to_vec()),
        Param::Text(v) => (oid::UNSPECIFIED, v.as_bytes().to_vec()),
        Param::Bytes(v) => (oid::BYTEA, v.clone()),
        Param::TimestampTz(micros) => (
            oid::TIMESTAMPTZ,
            (micros - PG_EPOCH_UNIX_MICROS).to_be_bytes().to_vec(),
        ),
        Param::Timestamp(micros) => (
            oid::TIMESTAMP,
            (micros - PG_EPOCH_UNIX_MICROS).to_be_bytes().to_vec(),
        ),
        Param::Date(days) => {
            let pg_days = i32::try_from(i64::from(*days) - PG_EPOCH_UNIX_DAYS)
                .map_err(|_| EngineError::unsupported("date parameter out of range"))?;
            (oid::DATE, pg_days.to_be_bytes().to_vec())
        }
        Param::Time(micros) => (oid::TIME, micros.to_be_bytes().to_vec()),
        Param::Uuid(bytes) => (oid::UUID, bytes.to_vec()),
        Param::Numeric(text) => (oid::NUMERIC, numeric::encode(text)?),
        Param::Json(text) => {
            // jsonb binary format: a version byte followed by the JSON text.
            let mut bytes = Vec::with_capacity(text.len() + 1);
            bytes.push(1);
            bytes.extend_from_slice(text.as_bytes());
            (oid::JSONB, bytes)
        }
        Param::IntArray(values) => (
            oid::INT8_ARRAY,
            pg_array(oid::INT8, values.iter().map(|v| v.to_be_bytes().to_vec())),
        ),
        Param::TextArray(values) => (
            oid::TEXT_ARRAY,
            pg_array(oid::TEXT, values.iter().map(|v| v.as_bytes().to_vec())),
        ),
    };
    Ok(PgRaw {
        oid,
        bytes: Some(bytes),
    })
}

/// Build PostgreSQL bind arguments.
pub fn pg_arguments(params: &[Param]) -> Result<PgArguments, EngineError> {
    let mut args = PgArguments::default();
    for param in params {
        args.add(pg_encode(param)?)
            .map_err(|e| EngineError::unsupported(format!("cannot encode parameter: {e}")))?;
    }
    Ok(args)
}

/// Build SQLite bind arguments.
///
/// Django's SQLite backend adapts dates, decimals and UUIDs to text before the
/// SQL is handed over, so only the storage classes SQLite actually has are valid
/// here. Anything else means the parameters were not prepared for SQLite.
pub fn sqlite_arguments(params: &[Param]) -> Result<SqliteArguments, EngineError> {
    let mut args = SqliteArguments::default();
    for param in params {
        let added = match param {
            Param::Null => args.add(Option::<i64>::None),
            Param::Bool(v) => args.add(*v),
            Param::Int(v) => args.add(*v),
            Param::Float(v) => args.add(*v),
            Param::Text(v) | Param::Numeric(v) | Param::Json(v) => args.add(v.clone()),
            Param::Bytes(v) => args.add(v.clone()),
            other => {
                return Err(EngineError::unsupported(format!(
                    "parameter {other:?} has no SQLite storage class"
                )));
            }
        };
        added.map_err(|e| EngineError::unsupported(format!("cannot encode parameter: {e}")))?;
    }
    Ok(args)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn encoded(param: Param) -> (u32, Option<Vec<u8>>) {
        let raw = pg_encode(&param).expect("encode");
        (raw.oid, raw.bytes)
    }

    #[test]
    fn integers_use_the_narrowest_matching_type() {
        assert_eq!(
            encoded(Param::Int(7)),
            (oid::INT4, Some(7i32.to_be_bytes().to_vec()))
        );
        assert_eq!(
            encoded(Param::Int(5_000_000_000)),
            (oid::INT8, Some(5_000_000_000i64.to_be_bytes().to_vec()))
        );
    }

    #[test]
    fn strings_leave_the_type_to_the_server() {
        assert_eq!(
            encoded(Param::Text("abc".into())),
            (oid::UNSPECIFIED, Some(b"abc".to_vec()))
        );
        assert_eq!(encoded(Param::Null), (oid::UNSPECIFIED, None));
    }

    #[test]
    fn temporal_values_are_rebased_to_the_postgres_epoch() {
        assert_eq!(
            encoded(Param::TimestampTz(PG_EPOCH_UNIX_MICROS)),
            (oid::TIMESTAMPTZ, Some(0i64.to_be_bytes().to_vec()))
        );
        assert_eq!(
            encoded(Param::Date(PG_EPOCH_UNIX_DAYS as i32 + 1)),
            (oid::DATE, Some(1i32.to_be_bytes().to_vec()))
        );
    }

    #[test]
    fn jsonb_carries_a_version_byte() {
        assert_eq!(
            encoded(Param::Json("{}".into())),
            (oid::JSONB, Some(vec![1, b'{', b'}']))
        );
    }

    #[test]
    fn arrays_use_the_one_dimensional_layout() {
        let (oid, bytes) = encoded(Param::IntArray(vec![1, 2]));
        assert_eq!(oid, oid::INT8_ARRAY);
        let bytes = bytes.expect("bytes");
        assert_eq!(&bytes[0..4], &1i32.to_be_bytes());
        assert_eq!(&bytes[8..12], &oid::INT8.to_be_bytes());
        assert_eq!(&bytes[12..16], &2i32.to_be_bytes());
        assert_eq!(bytes.len(), 20 + 2 * 12);
    }

    #[test]
    fn sqlite_rejects_values_django_would_have_adapted() {
        assert!(sqlite_arguments(&[Param::Int(1), Param::Text("x".into())]).is_ok());
        assert!(sqlite_arguments(&[Param::TimestampTz(0)]).is_err());
        assert!(sqlite_arguments(&[Param::Uuid([0; 16])]).is_err());
    }
}
