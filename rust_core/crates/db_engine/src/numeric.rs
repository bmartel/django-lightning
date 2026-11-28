//! PostgreSQL `numeric` binary format <-> plain decimal strings.
//!
//! Decimals are kept as text end to end so arbitrary precision survives intact;
//! converting through a float or a fixed-width decimal type would silently lose
//! digits on money columns.
//!
//! Wire layout: `ndigits`, `weight`, `sign`, `dscale` (four big-endian 16-bit
//! fields) followed by `ndigits` base-10000 digits. The value is
//! `sum(digit[i] * 10000^(weight - i))`.

use std::fmt::Write as _;

use crate::error::EngineError;

const SIGN_POSITIVE: u16 = 0x0000;
const SIGN_NEGATIVE: u16 = 0x4000;
const SIGN_NAN: u16 = 0xC000;
const SIGN_PINF: u16 = 0xD000;
const SIGN_NINF: u16 = 0xF000;

fn be16(bytes: &[u8], at: usize) -> u16 {
    u16::from_be_bytes([bytes[at], bytes[at + 1]])
}

/// Decode a binary `numeric` into its exact decimal representation.
pub fn decode(bytes: &[u8]) -> Result<String, EngineError> {
    if bytes.len() < 8 {
        return Err(EngineError::decode("numeric value is truncated"));
    }
    let ndigits = be16(bytes, 0) as usize;
    let weight = i32::from(be16(bytes, 2) as i16);
    let sign = be16(bytes, 4);
    let dscale = be16(bytes, 6) as usize;
    if bytes.len() != 8 + ndigits * 2 {
        return Err(EngineError::decode(
            "numeric value has an inconsistent length",
        ));
    }

    match sign {
        SIGN_NAN => return Ok("NaN".to_string()),
        SIGN_PINF => return Ok("Infinity".to_string()),
        SIGN_NINF => return Ok("-Infinity".to_string()),
        SIGN_POSITIVE | SIGN_NEGATIVE => {}
        other => {
            return Err(EngineError::decode(format!(
                "invalid numeric sign {other:#06x}"
            )));
        }
    }

    let digit = |index: i32| -> u16 {
        if index < 0 || index as usize >= ndigits {
            0
        } else {
            be16(bytes, 8 + index as usize * 2)
        }
    };

    let mut out = String::with_capacity(ndigits * 4 + dscale + 2);
    if sign == SIGN_NEGATIVE {
        out.push('-');
    }

    if weight < 0 {
        out.push('0');
    } else {
        for i in 0..=weight {
            // Writing to a `String` cannot fail.
            let _ = if i == 0 {
                write!(out, "{}", digit(i))
            } else {
                write!(out, "{:04}", digit(i))
            };
        }
    }

    if dscale > 0 {
        out.push('.');
        let frac_start = out.len();
        let mut index = weight + 1;
        while out.len() - frac_start < dscale {
            let _ = write!(out, "{:04}", digit(index));
            index += 1;
        }
        out.truncate(frac_start + dscale);
    }

    Ok(out)
}

/// Encode a plain decimal string (`-123.4500`, no exponent) as binary `numeric`.
pub fn encode(text: &str) -> Result<Vec<u8>, EngineError> {
    let invalid = || EngineError::unsupported(format!("'{text}' is not a plain decimal number"));

    let trimmed = text.trim();
    let (negative, unsigned) = match trimmed.as_bytes().first() {
        Some(b'-') => (true, &trimmed[1..]),
        Some(b'+') => (false, &trimmed[1..]),
        _ => (false, trimmed),
    };
    let (int_part, frac_part) = unsigned.split_once('.').unwrap_or((unsigned, ""));
    if int_part.is_empty() && frac_part.is_empty() {
        return Err(invalid());
    }
    if !int_part
        .bytes()
        .chain(frac_part.bytes())
        .all(|b| b.is_ascii_digit())
    {
        return Err(invalid());
    }
    if frac_part.len() > 16_383 || int_part.len() > 131_072 {
        return Err(invalid());
    }

    let int_part = int_part.trim_start_matches('0');
    let dscale = frac_part.len() as u16;

    let group = |chunk: &[u8]| -> u16 {
        chunk
            .iter()
            .fold(0u16, |acc, b| acc * 10 + u16::from(b - b'0'))
    };

    let mut digits: Vec<u16> = Vec::with_capacity((int_part.len() + frac_part.len()) / 4 + 2);

    // Integer groups are right-aligned on the decimal point: pad on the left.
    let int_bytes = int_part.as_bytes();
    let head = int_bytes.len() % 4;
    if head != 0 {
        digits.push(group(&int_bytes[..head]));
    }
    for chunk in int_bytes[head..].chunks(4) {
        digits.push(group(chunk));
    }
    let mut weight = digits.len() as i32 - 1;

    // Fraction groups are left-aligned on the decimal point: pad on the right.
    for chunk in frac_part.as_bytes().chunks(4) {
        let mut value = group(chunk);
        for _ in chunk.len()..4 {
            value *= 10;
        }
        digits.push(value);
    }

    let leading = digits.iter().take_while(|d| **d == 0).count();
    digits.drain(..leading);
    weight -= leading as i32;
    while digits.last() == Some(&0) {
        digits.pop();
    }

    let is_zero = digits.is_empty();
    if is_zero {
        weight = 0;
    }
    let weight = i16::try_from(weight).map_err(|_| invalid())?;
    let sign = if negative && !is_zero {
        SIGN_NEGATIVE
    } else {
        SIGN_POSITIVE
    };

    let mut out = Vec::with_capacity(8 + digits.len() * 2);
    out.extend_from_slice(&(digits.len() as u16).to_be_bytes());
    out.extend_from_slice(&weight.to_be_bytes());
    out.extend_from_slice(&sign.to_be_bytes());
    out.extend_from_slice(&dscale.to_be_bytes());
    for d in digits {
        out.extend_from_slice(&d.to_be_bytes());
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn raw(ndigits: u16, weight: i16, sign: u16, dscale: u16, digits: &[u16]) -> Vec<u8> {
        let mut out = Vec::new();
        out.extend_from_slice(&ndigits.to_be_bytes());
        out.extend_from_slice(&weight.to_be_bytes());
        out.extend_from_slice(&sign.to_be_bytes());
        out.extend_from_slice(&dscale.to_be_bytes());
        for d in digits {
            out.extend_from_slice(&d.to_be_bytes());
        }
        out
    }

    #[test]
    fn decodes_known_wire_values() {
        assert_eq!(decode(&raw(2, 0, 0, 2, &[123, 4500])).expect("d"), "123.45");
        assert_eq!(decode(&raw(1, -1, 0, 4, &[1])).expect("d"), "0.0001");
        assert_eq!(decode(&raw(1, -2, 0, 8, &[1])).expect("d"), "0.00000001");
        assert_eq!(decode(&raw(1, 1, 0, 0, &[1])).expect("d"), "10000");
        assert_eq!(decode(&raw(0, 0, 0, 0, &[])).expect("d"), "0");
        assert_eq!(decode(&raw(0, 0, 0, 2, &[])).expect("d"), "0.00");
        assert_eq!(
            decode(&raw(1, 0, SIGN_NEGATIVE, 1, &[7])).expect("d"),
            "-7.0"
        );
        assert_eq!(decode(&raw(0, 0, SIGN_NAN, 0, &[])).expect("d"), "NaN");
    }

    #[test]
    fn rejects_malformed_wire_values() {
        assert!(decode(&[0, 1]).is_err());
        assert!(decode(&raw(2, 0, 0, 0, &[1])).is_err());
        assert!(decode(&raw(0, 0, 0x1234, 0, &[])).is_err());
    }

    #[test]
    fn round_trips_exactly() {
        for text in [
            "0",
            "0.00",
            "1",
            "-1",
            "123.45",
            "-123.4500",
            "0.0001",
            "0.00000001",
            "10000",
            "100000000",
            "99999999.99999999",
            "12345678901234567890123456789012345678.123456789012345678901234567890",
            "-0.5",
            "1000000.000001",
        ] {
            let encoded = encode(text).expect("encode");
            assert_eq!(
                decode(&encoded).expect("decode"),
                text,
                "round trip of {text}"
            );
        }
    }

    #[test]
    fn normalizes_input_forms() {
        assert_eq!(decode(&encode("+007.10").expect("e")).expect("d"), "7.10");
        assert_eq!(decode(&encode(".5").expect("e")).expect("d"), "0.5");
        assert_eq!(decode(&encode("5.").expect("e")).expect("d"), "5");
        assert_eq!(decode(&encode("-0.00").expect("e")).expect("d"), "0.00");
    }

    #[test]
    fn rejects_non_plain_decimals() {
        for text in [
            "", "-", ".", "1e5", "NaN", "Infinity", "1,5", "0x10", "1.2.3",
        ] {
            assert!(encode(text).is_err(), "{text} should be rejected");
        }
    }
}
