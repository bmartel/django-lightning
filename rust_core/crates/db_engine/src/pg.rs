//! PostgreSQL binary result values -> JSON.

use std::net::{Ipv4Addr, Ipv6Addr};

use sqlx::postgres::{PgRow, PgTypeInfo, PgTypeKind, PgValueFormat};
use sqlx::{Row, TypeInfo, ValueRef};

use crate::error::EngineError;
use crate::query::Kind;
use crate::temporal::{self, PG_EPOCH_UNIX_DAYS, PG_EPOCH_UNIX_MICROS};
use crate::{json, numeric};

mod oid {
    pub const BOOL: u32 = 16;
    pub const BYTEA: u32 = 17;
    pub const CHAR: u32 = 18;
    pub const NAME: u32 = 19;
    pub const INT8: u32 = 20;
    pub const INT2: u32 = 21;
    pub const INT4: u32 = 23;
    pub const TEXT: u32 = 25;
    pub const OID: u32 = 26;
    pub const JSON: u32 = 114;
    pub const CIDR: u32 = 650;
    pub const FLOAT4: u32 = 700;
    pub const FLOAT8: u32 = 701;
    pub const INET: u32 = 869;
    pub const BPCHAR: u32 = 1042;
    pub const VARCHAR: u32 = 1043;
    pub const DATE: u32 = 1082;
    pub const TIME: u32 = 1083;
    pub const TIMESTAMP: u32 = 1114;
    pub const TIMESTAMPTZ: u32 = 1184;
    pub const NUMERIC: u32 = 1700;
    pub const UUID: u32 = 2950;
    pub const JSONB: u32 = 3802;

    /// Element type for the built-in one-dimensional array types we decode.
    pub fn array_element(array_oid: u32) -> Option<u32> {
        Some(match array_oid {
            1000 => BOOL,
            1001 => BYTEA,
            1005 => INT2,
            1007 => INT4,
            1009 => TEXT,
            1014 => BPCHAR,
            1015 => VARCHAR,
            1016 => INT8,
            1021 => FLOAT4,
            1022 => FLOAT8,
            1115 => TIMESTAMP,
            1182 => DATE,
            1183 => TIME,
            1185 => TIMESTAMPTZ,
            1231 => NUMERIC,
            2951 => UUID,
            199 => JSON,
            3807 => JSONB,
            1041 => INET,
            651 => CIDR,
            _ => return None,
        })
    }
}

fn fixed<const N: usize>(bytes: &[u8], what: &str) -> Result<[u8; N], EngineError> {
    bytes.try_into().map_err(|_| {
        EngineError::decode(format!(
            "{what} value has {} bytes, expected {N}",
            bytes.len()
        ))
    })
}

/// Format an IPv6 address the way PostgreSQL prints `inet` values.
///
/// PostgreSQL shows the last 32 bits in dotted-quad form for IPv4-compatible
/// (`::1.2.3.4`) as well as IPv4-mapped (`::ffff:1.2.3.4`) addresses; Rust's
/// `Display` only does so for the mapped form.
fn format_ipv6(octets: [u8; 16]) -> String {
    let address = Ipv6Addr::from(octets);
    let words = address.segments();
    let leading_zero_words = words.iter().take_while(|word| **word == 0).count();
    let embeds_ipv4 = match leading_zero_words {
        6 => true,
        // `::` and `::1` are plain IPv6, not embedded IPv4.
        7 => words[7] > 1,
        5 => words[5] == 0xffff,
        _ => false,
    };
    if !embeds_ipv4 {
        return address.to_string();
    }
    let v4 = Ipv4Addr::new(octets[12], octets[13], octets[14], octets[15]);
    if leading_zero_words == 5 {
        format!("::ffff:{v4}")
    } else {
        format!("::{v4}")
    }
}

fn write_network(
    buf: &mut Vec<u8>,
    bytes: &[u8],
    always_show_prefix: bool,
) -> Result<(), EngineError> {
    // family, prefix bits, is_cidr flag, address length, address bytes
    if bytes.len() < 4 {
        return Err(EngineError::decode("network address value is truncated"));
    }
    let bits = bytes[1];
    let addr = &bytes[4..];
    if usize::from(bytes[3]) != addr.len() {
        return Err(EngineError::decode(
            "network address has an inconsistent length",
        ));
    }
    let (text, full) = match addr.len() {
        4 => (Ipv4Addr::from(fixed::<4>(addr, "inet")?).to_string(), 32),
        16 => (format_ipv6(fixed::<16>(addr, "inet")?), 128),
        _ => return Err(EngineError::decode("network address has an unknown family")),
    };
    if always_show_prefix || bits != full {
        json::write_str(buf, &format!("{text}/{bits}"));
    } else {
        json::write_str(buf, &text);
    }
    Ok(())
}

fn write_numeric(buf: &mut Vec<u8>, bytes: &[u8], kind: Kind) -> Result<(), EngineError> {
    let text = numeric::decode(bytes)?;
    let finite = text.as_bytes().last().is_some_and(u8::is_ascii_digit);
    match kind {
        // Aggregates such as SUM(bigint) come back as numeric even though the
        // queryset declares an integer or float; emit a bare JSON number then.
        Kind::Int | Kind::Float if finite => {
            let trimmed = if kind == Kind::Int && text.contains('.') {
                text.trim_end_matches('0').trim_end_matches('.')
            } else {
                text.as_str()
            };
            buf.extend_from_slice(trimmed.as_bytes());
        }
        Kind::Int | Kind::Float => json::write_null(buf),
        _ => json::write_str(buf, &text),
    }
    Ok(())
}

fn write_array(buf: &mut Vec<u8>, element_oid: u32, bytes: &[u8]) -> Result<(), EngineError> {
    let truncated = || EngineError::decode("array value is truncated");
    let read_i32 = |at: usize| -> Result<i32, EngineError> {
        let chunk = bytes.get(at..at + 4).ok_or_else(truncated)?;
        Ok(i32::from_be_bytes(fixed::<4>(chunk, "array header")?))
    };

    let ndim = read_i32(0)?;
    if ndim == 0 {
        buf.extend_from_slice(b"[]");
        return Ok(());
    }
    if ndim != 1 {
        return Err(EngineError::unsupported("multi-dimensional arrays"));
    }
    let len = usize::try_from(read_i32(12)?).map_err(|_| truncated())?;
    let mut at = 20usize;

    buf.push(b'[');
    for index in 0..len {
        if index > 0 {
            buf.push(b',');
        }
        let element_len = read_i32(at)?;
        at += 4;
        if element_len < 0 {
            json::write_null(buf);
            continue;
        }
        let element_len = element_len as usize;
        let element = bytes.get(at..at + element_len).ok_or_else(truncated)?;
        at += element_len;
        write_value(buf, element_oid, element, Kind::Auto)?;
    }
    buf.push(b']');
    Ok(())
}

/// Write one non-null binary value of type `type_oid`.
pub fn write_value(
    buf: &mut Vec<u8>,
    type_oid: u32,
    bytes: &[u8],
    kind: Kind,
) -> Result<(), EngineError> {
    match type_oid {
        oid::BOOL => json::write_bool(buf, fixed::<1>(bytes, "bool")?[0] != 0),
        oid::INT2 => json::write_i64(buf, i64::from(i16::from_be_bytes(fixed(bytes, "int2")?))),
        oid::INT4 => json::write_i64(buf, i64::from(i32::from_be_bytes(fixed(bytes, "int4")?))),
        oid::INT8 => json::write_i64(buf, i64::from_be_bytes(fixed(bytes, "int8")?)),
        oid::OID => json::write_i64(buf, i64::from(u32::from_be_bytes(fixed(bytes, "oid")?))),
        oid::FLOAT4 => json::write_f32(buf, f32::from_be_bytes(fixed(bytes, "float4")?)),
        oid::FLOAT8 => json::write_f64(buf, f64::from_be_bytes(fixed(bytes, "float8")?)),
        oid::TEXT | oid::VARCHAR | oid::BPCHAR | oid::NAME | oid::CHAR => {
            json::write_utf8(buf, bytes)?;
        }
        oid::NUMERIC => write_numeric(buf, bytes, kind)?,
        oid::UUID => json::write_uuid(buf, &fixed::<16>(bytes, "uuid")?),
        oid::TIMESTAMPTZ => {
            let micros = i64::from_be_bytes(fixed(bytes, "timestamptz")?);
            let unix = micros
                .checked_add(PG_EPOCH_UNIX_MICROS)
                .ok_or_else(|| EngineError::decode("timestamp out of supported range"))?;
            temporal::write_timestamp(buf, unix, true)?;
        }
        oid::TIMESTAMP => {
            let micros = i64::from_be_bytes(fixed(bytes, "timestamp")?);
            let unix = micros
                .checked_add(PG_EPOCH_UNIX_MICROS)
                .ok_or_else(|| EngineError::decode("timestamp out of supported range"))?;
            temporal::write_timestamp(buf, unix, false)?;
        }
        oid::DATE => {
            let days = i64::from(i32::from_be_bytes(fixed(bytes, "date")?));
            temporal::write_date(buf, days + PG_EPOCH_UNIX_DAYS)?;
        }
        oid::TIME => temporal::write_time(buf, i64::from_be_bytes(fixed(bytes, "time")?))?,
        // The server already validated these documents; pass them through verbatim.
        oid::JSON => buf.extend_from_slice(bytes),
        oid::JSONB => match bytes.split_first() {
            Some((1, document)) => buf.extend_from_slice(document),
            _ => return Err(EngineError::decode("unknown jsonb wire version")),
        },
        oid::BYTEA => json::write_base64(buf, bytes),
        oid::INET => write_network(buf, bytes, false)?,
        oid::CIDR => write_network(buf, bytes, true)?,
        other => {
            if let Some(element_oid) = oid::array_element(other) {
                return write_array(buf, element_oid, bytes);
            }
            return Err(EngineError::unsupported(format!(
                "column type with OID {other}"
            )));
        }
    }
    Ok(())
}

/// Whether a type outside the built-in table uses the plain text wire format.
///
/// Enums send their label and `citext` sends its text, so those can be rendered
/// as strings. Every other unknown type (intervals, MAC addresses, ranges,
/// geometry, ...) has a binary layout of its own; its bytes may happen to be
/// valid UTF-8, so they must never be guessed at.
fn is_text_like_extension_type(type_info: &PgTypeInfo, kind: Kind) -> bool {
    if kind != Kind::Str {
        return false;
    }
    matches!(type_info.kind(), PgTypeKind::Enum(_))
        || type_info.name().eq_ignore_ascii_case("citext")
}

/// Write column `index` of `row` as a JSON value.
pub fn write_column(
    buf: &mut Vec<u8>,
    row: &PgRow,
    index: usize,
    kind: Kind,
) -> Result<(), EngineError> {
    let raw = row.try_get_raw(index)?;
    if raw.is_null() {
        json::write_null(buf);
        return Ok(());
    }
    if raw.format() != PgValueFormat::Binary {
        return Err(EngineError::unsupported("text-format result values"));
    }
    let type_info = raw.type_info();
    let type_oid = type_info
        .oid()
        .map(|oid| oid.0)
        .ok_or_else(|| EngineError::unsupported("column type without a resolved OID"))?;
    let bytes = raw
        .as_bytes()
        .map_err(|e| EngineError::decode(e.to_string()))?;
    if is_text_like_extension_type(&type_info, kind) {
        return json::write_utf8(buf, bytes);
    }
    write_value(buf, type_oid, bytes, kind)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn render(type_oid: u32, bytes: &[u8], kind: Kind) -> Result<String, EngineError> {
        let mut buf = Vec::new();
        write_value(&mut buf, type_oid, bytes, kind)?;
        Ok(String::from_utf8(buf).expect("utf8"))
    }

    #[test]
    fn scalars() {
        assert_eq!(render(oid::BOOL, &[1], Kind::Auto).expect("v"), "true");
        assert_eq!(
            render(oid::INT2, &7i16.to_be_bytes(), Kind::Auto).expect("v"),
            "7"
        );
        assert_eq!(
            render(oid::INT4, &(-7i32).to_be_bytes(), Kind::Auto).expect("v"),
            "-7"
        );
        assert_eq!(
            render(oid::INT8, &i64::MAX.to_be_bytes(), Kind::Auto).expect("v"),
            "9223372036854775807"
        );
        assert_eq!(
            render(oid::FLOAT8, &1.5f64.to_be_bytes(), Kind::Auto).expect("v"),
            "1.5"
        );
        assert_eq!(
            render(oid::FLOAT4, &1.1f32.to_be_bytes(), Kind::Auto).expect("v"),
            "1.1"
        );
        assert_eq!(
            render(oid::TEXT, "a\"b".as_bytes(), Kind::Auto).expect("v"),
            r#""a\"b""#
        );
        assert!(render(oid::INT4, &[0, 1], Kind::Auto).is_err());
    }

    #[test]
    fn temporal_values() {
        assert_eq!(
            render(oid::TIMESTAMPTZ, &0i64.to_be_bytes(), Kind::Auto).expect("v"),
            "\"2000-01-01T00:00:00Z\""
        );
        assert_eq!(
            render(oid::TIMESTAMP, &1_500_000i64.to_be_bytes(), Kind::Auto).expect("v"),
            "\"2000-01-01T00:00:01.500000\""
        );
        assert_eq!(
            render(oid::DATE, &59i32.to_be_bytes(), Kind::Auto).expect("v"),
            "\"2000-02-29\""
        );
        assert!(render(oid::TIMESTAMPTZ, &i64::MAX.to_be_bytes(), Kind::Auto).is_err());
    }

    #[test]
    fn numerics_follow_the_declared_kind() {
        let value = numeric::encode("42.000").expect("encode");
        assert_eq!(
            render(oid::NUMERIC, &value, Kind::Decimal { scale: None }).expect("v"),
            "\"42.000\""
        );
        assert_eq!(
            render(oid::NUMERIC, &value, Kind::Auto).expect("v"),
            "\"42.000\""
        );
        assert_eq!(render(oid::NUMERIC, &value, Kind::Int).expect("v"), "42");
        assert_eq!(
            render(oid::NUMERIC, &value, Kind::Float).expect("v"),
            "42.000"
        );
        let hundred = numeric::encode("100").expect("encode");
        assert_eq!(render(oid::NUMERIC, &hundred, Kind::Int).expect("v"), "100");
    }

    #[test]
    fn json_documents_pass_through() {
        assert_eq!(
            render(oid::JSON, br#"{"a":1}"#, Kind::Json).expect("v"),
            r#"{"a":1}"#
        );
        assert_eq!(
            render(oid::JSONB, b"\x01[1,2]", Kind::Json).expect("v"),
            "[1,2]"
        );
        assert!(render(oid::JSONB, b"\x02[1,2]", Kind::Json).is_err());
    }

    #[test]
    fn network_addresses() {
        assert_eq!(
            render(oid::INET, &[2, 32, 0, 4, 192, 168, 1, 5], Kind::Str).expect("v"),
            "\"192.168.1.5\""
        );
        assert_eq!(
            render(oid::INET, &[2, 24, 0, 4, 192, 168, 1, 5], Kind::Str).expect("v"),
            "\"192.168.1.5/24\""
        );
        assert_eq!(
            render(oid::CIDR, &[2, 32, 1, 4, 10, 0, 0, 1], Kind::Str).expect("v"),
            "\"10.0.0.1/32\""
        );
    }

    #[test]
    fn one_dimensional_arrays() {
        let mut bytes = Vec::new();
        for header in [1i32, 1, oid::INT4 as i32, 3, 1] {
            bytes.extend_from_slice(&header.to_be_bytes());
        }
        bytes.extend_from_slice(&4i32.to_be_bytes());
        bytes.extend_from_slice(&10i32.to_be_bytes());
        bytes.extend_from_slice(&(-1i32).to_be_bytes());
        bytes.extend_from_slice(&4i32.to_be_bytes());
        bytes.extend_from_slice(&30i32.to_be_bytes());
        assert_eq!(render(1007, &bytes, Kind::Auto).expect("v"), "[10,null,30]");

        let empty = [0i32, 0, oid::INT4 as i32]
            .iter()
            .flat_map(|v| v.to_be_bytes())
            .collect::<Vec<_>>();
        assert_eq!(render(1007, &empty, Kind::Auto).expect("v"), "[]");
        assert!(render(1007, &bytes[..22], Kind::Auto).is_err());
    }

    #[test]
    fn unknown_type_bytes_are_never_guessed_to_be_text() {
        // An interval or MAC address can be valid UTF-8 by accident.
        for kind in [Kind::Str, Kind::Auto] {
            assert!(matches!(
                render(99_999, b"Mixed", kind),
                Err(EngineError::Unsupported(_))
            ));
            assert!(matches!(
                render(1186, &[0; 16], kind),
                Err(EngineError::Unsupported(_))
            ));
            assert!(matches!(
                render(829, &[8, 0, 43, 1, 2, 3], kind),
                Err(EngineError::Unsupported(_))
            ));
        }
    }

    #[test]
    fn ipv6_matches_postgres_formatting() {
        let v6 = |text: &str| format_ipv6(text.parse::<Ipv6Addr>().expect("ipv6").octets());
        assert_eq!(v6("::1.2.3.4"), "::1.2.3.4");
        assert_eq!(v6("::ffff:1.2.3.4"), "::ffff:1.2.3.4");
        assert_eq!(v6("::1"), "::1");
        assert_eq!(v6("::"), "::");
        assert_eq!(v6("2001:db8::1"), "2001:db8::1");
        assert_eq!(v6("::0.0.1.0"), "::0.0.1.0");
    }
}
