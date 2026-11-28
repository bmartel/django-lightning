//! SQLite result values -> JSON.
//!
//! SQLite stores a value under one of five storage classes regardless of the
//! column's declared type, and Django maps its richer field types onto them
//! (booleans as integers, datetimes and UUIDs as text, JSON as text). The declared
//! [`Kind`] of each output column is what turns those back into the right JSON.

use sqlx::sqlite::{Sqlite, SqliteRow, SqliteValueRef};
use sqlx::{Decode, Row, TypeInfo, ValueRef};

use crate::error::EngineError;
use crate::json;
use crate::query::Kind;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Storage {
    Integer,
    Real,
    Text,
    Blob,
}

fn storage_of(raw: &SqliteValueRef<'_>) -> Result<Storage, EngineError> {
    // For a non-null value this is the value's actual storage class.
    match raw.type_info().name() {
        "INTEGER" | "BOOLEAN" => Ok(Storage::Integer),
        "REAL" => Ok(Storage::Real),
        "TEXT" | "DATETIME" | "DATE" | "TIME" => Ok(Storage::Text),
        "BLOB" => Ok(Storage::Blob),
        other => Err(EngineError::unsupported(format!(
            "SQLite storage class {other}"
        ))),
    }
}

fn decode<'r, T: Decode<'r, Sqlite>>(raw: SqliteValueRef<'r>) -> Result<T, EngineError> {
    T::decode(raw).map_err(|e| EngineError::decode(e.to_string()))
}

fn mismatch(kind: Kind, storage: Storage) -> EngineError {
    EngineError::unsupported(format!("{kind:?} column stored as SQLite {storage:?}"))
}

/// `2026-07-27 12:00:00[.ffffff]` -> `2026-07-27T12:00:00[.ffffff]Z`.
///
/// SQLite does not enforce column types, so the text can be anything. Only the
/// exact layout Django writes is converted here; anything else is reported as a
/// decode error so the caller hands the query to the ORM, whose own parsing rules
/// then decide what the value means. Every index below is a byte index into
/// ASCII-only data, so no slice can fall inside a multi-byte character.
fn write_datetime(buf: &mut Vec<u8>, text: &str, utc: bool) -> Result<(), EngineError> {
    let bytes = text.as_bytes();
    let digits = |range: std::ops::Range<usize>| bytes[range].iter().all(u8::is_ascii_digit);
    let well_formed = text.is_ascii()
        && bytes.len() >= 19
        && digits(0..4)
        && bytes[4] == b'-'
        && digits(5..7)
        && bytes[7] == b'-'
        && digits(8..10)
        && matches!(bytes[10], b' ' | b'T')
        && digits(11..13)
        && bytes[13] == b':'
        && digits(14..16)
        && bytes[16] == b':'
        && digits(17..19)
        && is_fraction_and_zone(&bytes[19..]);
    if !well_formed {
        return Err(EngineError::decode(
            "datetime column holds text in an unexpected format",
        ));
    }
    let date = &text[..10];
    let rest = &text[11..];
    // An explicit zero offset is the same instant as `Z`; any other suffix is kept.
    let (clock, had_zero_offset) = match rest.strip_suffix("+00:00") {
        Some(clock) => (clock, true),
        None => (rest, false),
    };
    // `clock` starts with `HH:MM:SS`; a zone designator can only come after it.
    let has_zone = clock.ends_with('Z')
        || clock.as_bytes()[8..]
            .iter()
            .any(|b| matches!(b, b'+' | b'-'));
    let mut out = String::with_capacity(text.len() + 1);
    out.push_str(date);
    out.push('T');
    out.push_str(clock);
    if had_zero_offset || (utc && !has_zone) {
        out.push('Z');
    }
    json::write_str(buf, &out);
    Ok(())
}

/// What may follow `HH:MM:SS`: an optional fraction of 1-6 digits, then an
/// optional `Z` or `+HH:MM` / `-HH:MM` offset.
fn is_fraction_and_zone(mut tail: &[u8]) -> bool {
    if let Some((b'.', rest)) = tail.split_first() {
        let digits = rest.iter().take_while(|b| b.is_ascii_digit()).count();
        if !(1..=6).contains(&digits) {
            return false;
        }
        tail = &rest[digits..];
    }
    match tail {
        [] | [b'Z'] => true,
        [b'+' | b'-', h1, h2, b':', m1, m2] => [h1, h2, m1, m2].iter().all(|b| b.is_ascii_digit()),
        _ => false,
    }
}

fn write_uuid(buf: &mut Vec<u8>, text: &str) {
    // Django stores UUIDs in SQLite as 32 hex digits; render the canonical form.
    if text.len() == 32 && text.bytes().all(|b| b.is_ascii_hexdigit()) {
        let lower = text.to_ascii_lowercase();
        let hyphenated = format!(
            "{}-{}-{}-{}-{}",
            &lower[0..8],
            &lower[8..12],
            &lower[12..16],
            &lower[16..20],
            &lower[20..32]
        );
        json::write_str(buf, &hyphenated);
    } else {
        json::write_str(buf, text);
    }
}

fn write_json(buf: &mut Vec<u8>, text: &str) -> Result<(), EngineError> {
    // Unlike PostgreSQL, SQLite does not guarantee the column holds valid JSON,
    // and an invalid fragment would corrupt the whole response body.
    serde_json::from_str::<serde::de::IgnoredAny>(text)
        .map_err(|_| EngineError::decode("JSON column contains an invalid document"))?;
    buf.extend_from_slice(text.as_bytes());
    Ok(())
}

fn write_by_storage(
    buf: &mut Vec<u8>,
    raw: SqliteValueRef<'_>,
    storage: Storage,
) -> Result<(), EngineError> {
    match storage {
        Storage::Integer => json::write_i64(buf, decode::<i64>(raw)?),
        Storage::Real => json::write_f64(buf, decode::<f64>(raw)?),
        Storage::Text => json::write_str(buf, decode::<&str>(raw)?),
        Storage::Blob => json::write_base64(buf, decode::<&[u8]>(raw)?),
    }
    Ok(())
}

/// Write column `index` of `row` as a JSON value.
pub fn write_column(
    buf: &mut Vec<u8>,
    row: &SqliteRow,
    index: usize,
    kind: Kind,
    utc: bool,
) -> Result<(), EngineError> {
    let raw = row.try_get_raw(index)?;
    if raw.is_null() {
        json::write_null(buf);
        return Ok(());
    }
    let storage = storage_of(&raw)?;

    match (kind, storage) {
        (Kind::Auto | Kind::Str, _) => write_by_storage(buf, raw, storage)?,

        (Kind::Bool, Storage::Integer) => json::write_bool(buf, decode::<i64>(raw)? != 0),

        (Kind::Int, Storage::Integer) => json::write_i64(buf, decode::<i64>(raw)?),
        (Kind::Int, Storage::Real) => {
            let value = decode::<f64>(raw)?;
            if value.fract() == 0.0 && value.abs() < 9.0e15 {
                json::write_i64(buf, value as i64);
            } else {
                json::write_f64(buf, value);
            }
        }

        (Kind::Float, Storage::Real) => json::write_f64(buf, decode::<f64>(raw)?),
        (Kind::Float, Storage::Integer) => json::write_f64(buf, decode::<i64>(raw)? as f64),

        // SQLite keeps decimals as integers or floats; the field's declared scale
        // is needed to print them the way the ORM's Decimal conversion does.
        (Kind::Decimal { scale: Some(scale) }, Storage::Real) => {
            let value = decode::<f64>(raw)?;
            json::write_str(buf, &format!("{value:.*}", usize::from(scale)));
        }
        (Kind::Decimal { scale: Some(scale) }, Storage::Integer) => {
            let value = decode::<i64>(raw)?;
            if scale == 0 {
                json::write_str(buf, &value.to_string());
            } else {
                json::write_str(
                    buf,
                    &format!("{value}.{:0<width$}", "", width = usize::from(scale)),
                );
            }
        }
        (Kind::Decimal { .. }, Storage::Text) => json::write_str(buf, decode::<&str>(raw)?),

        (Kind::DateTime, Storage::Text) => write_datetime(buf, decode::<&str>(raw)?, utc)?,
        (Kind::Date | Kind::Time, Storage::Text) => json::write_str(buf, decode::<&str>(raw)?),
        (Kind::Uuid, Storage::Text) => write_uuid(buf, decode::<&str>(raw)?),

        (Kind::Json, Storage::Text) => write_json(buf, decode::<&str>(raw)?)?,
        (Kind::Json, Storage::Integer | Storage::Real) => write_by_storage(buf, raw, storage)?,

        (Kind::Bytes, Storage::Blob) => json::write_base64(buf, decode::<&[u8]>(raw)?),
        (Kind::Bytes, Storage::Text) => json::write_base64(buf, decode::<&str>(raw)?.as_bytes()),

        (kind, storage) => return Err(mismatch(kind, storage)),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn datetime(text: &str, utc: bool) -> Result<String, EngineError> {
        let mut buf = Vec::new();
        write_datetime(&mut buf, text, utc)?;
        Ok(String::from_utf8(buf).expect("utf8"))
    }

    #[test]
    fn datetimes_are_normalized_to_iso_8601() {
        let ok = |text, utc| datetime(text, utc).expect("well-formed datetime");
        assert_eq!(ok("2026-07-27 12:00:00", true), "\"2026-07-27T12:00:00Z\"");
        assert_eq!(
            ok("2026-07-27 12:00:00.123456", true),
            "\"2026-07-27T12:00:00.123456Z\""
        );
        assert_eq!(ok("2026-07-27 12:00:00", false), "\"2026-07-27T12:00:00\"");
        assert_eq!(
            ok("2026-07-27T12:00:00+00:00", true),
            "\"2026-07-27T12:00:00Z\""
        );
        assert_eq!(
            ok("2026-07-27 12:00:00+02:00", true),
            "\"2026-07-27T12:00:00+02:00\""
        );
        assert_eq!(ok("2026-07-27 12:00:00Z", true), "\"2026-07-27T12:00:00Z\"");
    }

    #[test]
    fn unexpected_datetime_text_is_declined_and_never_panics() {
        // Includes multi-byte characters at and around every offset the parser reads.
        for text in [
            "not a date",
            "2026-07-27 12:00",
            "2026-07-27 12:00:0é",
            "2026-07-27é12:00:00",
            "é026-07-27 12:00:00",
            "2026/07/27 12:00:00",
            "日本語日本語日本語日本語日本語日本語日本語",
            "2026-07-27 12:00:00 trailing words",
            "2026-07-27 12:00:00.",
            "2026-07-27 12:00:00.1234567",
            "2026-07-27 12:00:00+2",
            "2026-07-27 12:00:00\"",
            "",
        ] {
            assert!(
                matches!(datetime(text, true), Err(EngineError::Decode(_))),
                "{text}"
            );
        }
    }

    #[test]
    fn uuids_are_hyphenated() {
        let mut buf = Vec::new();
        write_uuid(&mut buf, "019A2B3C4D5E7F8091A2B3C4D5E6F708");
        assert_eq!(buf, b"\"019a2b3c-4d5e-7f80-91a2-b3c4d5e6f708\"");

        let mut buf = Vec::new();
        write_uuid(&mut buf, "019a2b3c-4d5e-7f80-91a2-b3c4d5e6f708");
        assert_eq!(buf, b"\"019a2b3c-4d5e-7f80-91a2-b3c4d5e6f708\"");
    }

    #[test]
    fn invalid_json_is_rejected() {
        let mut buf = Vec::new();
        assert!(write_json(&mut buf, r#"{"a": [1, 2]}"#).is_ok());
        assert_eq!(buf, br#"{"a": [1, 2]}"#);
        assert!(write_json(&mut Vec::new(), "{oops").is_err());
        assert!(write_json(&mut Vec::new(), "1, \"x\": 2").is_err());
    }
}
