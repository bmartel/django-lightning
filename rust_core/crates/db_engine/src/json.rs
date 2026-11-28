//! Minimal JSON writers used on the hot path.

use base64::Engine as _;
use base64::engine::general_purpose::STANDARD;

use crate::error::EngineError;

/// Append `s` as a JSON string literal (quoted and escaped).
pub fn write_str(buf: &mut Vec<u8>, s: &str) {
    // Writing into a `Vec<u8>` cannot fail, and `&str` always serializes.
    let _ = serde_json::to_writer(&mut *buf, s);
}

/// Append raw bytes as a JSON string, rejecting invalid UTF-8.
pub fn write_utf8(buf: &mut Vec<u8>, bytes: &[u8]) -> Result<(), EngineError> {
    let s = std::str::from_utf8(bytes)
        .map_err(|_| EngineError::decode("text column contains invalid UTF-8"))?;
    write_str(buf, s);
    Ok(())
}

pub fn write_i64(buf: &mut Vec<u8>, v: i64) {
    buf.extend_from_slice(itoa::Buffer::new().format(v).as_bytes());
}

/// Append a float. JSON has no NaN/Infinity, so those become `null`, matching
/// what strict JSON encoders do.
pub fn write_f64(buf: &mut Vec<u8>, v: f64) {
    if v.is_finite() {
        buf.extend_from_slice(ryu::Buffer::new().format_finite(v).as_bytes());
    } else {
        buf.extend_from_slice(b"null");
    }
}

pub fn write_f32(buf: &mut Vec<u8>, v: f32) {
    if v.is_finite() {
        buf.extend_from_slice(ryu::Buffer::new().format_finite(v).as_bytes());
    } else {
        buf.extend_from_slice(b"null");
    }
}

pub fn write_bool(buf: &mut Vec<u8>, v: bool) {
    buf.extend_from_slice(if v { b"true" } else { b"false" });
}

pub fn write_null(buf: &mut Vec<u8>) {
    buf.extend_from_slice(b"null");
}

/// Append binary data as a base64 JSON string.
pub fn write_base64(buf: &mut Vec<u8>, bytes: &[u8]) {
    buf.push(b'"');
    let start = buf.len();
    buf.resize(start + bytes.len().div_ceil(3) * 4, 0);
    // The buffer was sized for the padded output above, so this cannot fail.
    let written = STANDARD.encode_slice(bytes, &mut buf[start..]).unwrap_or(0);
    buf.truncate(start + written);
    buf.push(b'"');
}

/// Append a UUID given as 16 raw bytes in canonical hyphenated lowercase form.
pub fn write_uuid(buf: &mut Vec<u8>, bytes: &[u8; 16]) {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    buf.push(b'"');
    for (i, b) in bytes.iter().enumerate() {
        if matches!(i, 4 | 6 | 8 | 10) {
            buf.push(b'-');
        }
        buf.push(HEX[(b >> 4) as usize]);
        buf.push(HEX[(b & 0x0f) as usize]);
    }
    buf.push(b'"');
}

/// Pre-encode an object key as `"name":` so it can be copied per row.
pub fn encode_key(name: &str) -> Vec<u8> {
    let mut key = Vec::with_capacity(name.len() + 3);
    write_str(&mut key, name);
    key.push(b':');
    key
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(f: impl FnOnce(&mut Vec<u8>)) -> String {
        let mut buf = Vec::new();
        f(&mut buf);
        String::from_utf8(buf).expect("utf8")
    }

    #[test]
    fn escapes_strings() {
        assert_eq!(
            s(|b| write_str(b, "a\"b\\c\n\u{1}")),
            r#""a\"b\\c\n\u0001""#
        );
        assert_eq!(s(|b| write_str(b, "héllo ✓")), "\"héllo ✓\"");
    }

    #[test]
    fn rejects_invalid_utf8() {
        let mut buf = Vec::new();
        assert!(write_utf8(&mut buf, &[0xff, 0xfe]).is_err());
    }

    #[test]
    fn writes_numbers() {
        assert_eq!(s(|b| write_i64(b, -42)), "-42");
        assert_eq!(s(|b| write_f64(b, 1.5)), "1.5");
        assert_eq!(s(|b| write_f64(b, f64::NAN)), "null");
        assert_eq!(s(|b| write_f64(b, f64::INFINITY)), "null");
        assert_eq!(s(|b| write_f32(b, 1.1)), "1.1");
    }

    #[test]
    fn writes_base64() {
        assert_eq!(s(|b| write_base64(b, b"")), "\"\"");
        assert_eq!(s(|b| write_base64(b, b"f")), "\"Zg==\"");
        assert_eq!(s(|b| write_base64(b, b"foobar")), "\"Zm9vYmFy\"");
    }

    #[test]
    fn writes_uuid() {
        let bytes = [
            0x01, 0x9a, 0x2b, 0x3c, 0x4d, 0x5e, 0x7f, 0x80, 0x91, 0xa2, 0xb3, 0xc4, 0xd5, 0xe6,
            0xf7, 0x08,
        ];
        assert_eq!(
            s(|b| write_uuid(b, &bytes)),
            "\"019a2b3c-4d5e-7f80-91a2-b3c4d5e6f708\""
        );
    }

    #[test]
    fn encodes_keys() {
        assert_eq!(encode_key("id"), b"\"id\":");
        assert_eq!(encode_key("we\"ird"), b"\"we\\\"ird\":");
    }
}
