//! Calendar arithmetic and ISO 8601 formatting without a date-time dependency.
//!
//! PostgreSQL sends dates and timestamps as integers relative to 2000-01-01; the
//! functions here convert those to the proleptic Gregorian calendar and write the
//! same text the Python encoder produces for `date`, `time` and `datetime`.

use crate::error::EngineError;

const MICROS_PER_SECOND: i64 = 1_000_000;
const MICROS_PER_DAY: i64 = 86_400 * MICROS_PER_SECOND;

/// Days between 1970-01-01 and 2000-01-01 (the PostgreSQL epoch).
pub const PG_EPOCH_UNIX_DAYS: i64 = 10_957;
/// Microseconds between 1970-01-01 and 2000-01-01.
pub const PG_EPOCH_UNIX_MICROS: i64 = PG_EPOCH_UNIX_DAYS * MICROS_PER_DAY;

/// Convert days since 1970-01-01 to `(year, month, day)`.
///
/// Howard Hinnant's `civil_from_days` algorithm, exact over the full range used here.
pub fn civil_from_days(days: i64) -> (i64, u32, u32) {
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let day = (doy - (153 * mp + 2) / 5 + 1) as u32;
    let month = if mp < 10 { mp + 3 } else { mp - 9 } as u32;
    let year = yoe + era * 400 + i64::from(month <= 2);
    (year, month, day)
}

fn push2(buf: &mut Vec<u8>, v: u32) {
    buf.push(b'0' + (v / 10 % 10) as u8);
    buf.push(b'0' + (v % 10) as u8);
}

fn push_date(buf: &mut Vec<u8>, unix_days: i64) -> Result<(), EngineError> {
    let (year, month, day) = civil_from_days(unix_days);
    // Python's `datetime` covers years 1..=9999; anything else (including
    // PostgreSQL's `infinity`) cannot round-trip through the ORM path either.
    if !(1..=9999).contains(&year) {
        return Err(EngineError::decode(format!(
            "date out of supported range (year {year})"
        )));
    }
    let year = year as u32;
    push2(buf, year / 100);
    push2(buf, year % 100);
    buf.push(b'-');
    push2(buf, month);
    buf.push(b'-');
    push2(buf, day);
    Ok(())
}

fn push_time(buf: &mut Vec<u8>, micros_of_day: i64) {
    let secs = micros_of_day / MICROS_PER_SECOND;
    let micros = (micros_of_day % MICROS_PER_SECOND) as u32;
    push2(buf, (secs / 3600) as u32);
    buf.push(b':');
    push2(buf, (secs / 60 % 60) as u32);
    buf.push(b':');
    push2(buf, (secs % 60) as u32);
    if micros != 0 {
        buf.push(b'.');
        push2(buf, micros / 10_000);
        push2(buf, micros / 100 % 100);
        push2(buf, micros % 100);
    }
}

/// Write `"YYYY-MM-DD"` for a day count relative to 1970-01-01.
pub fn write_date(buf: &mut Vec<u8>, unix_days: i64) -> Result<(), EngineError> {
    buf.push(b'"');
    push_date(buf, unix_days)?;
    buf.push(b'"');
    Ok(())
}

/// Write `"HH:MM:SS[.ffffff]"` for microseconds since midnight.
pub fn write_time(buf: &mut Vec<u8>, micros_of_day: i64) -> Result<(), EngineError> {
    if !(0..=MICROS_PER_DAY).contains(&micros_of_day) {
        return Err(EngineError::decode("time of day out of range"));
    }
    buf.push(b'"');
    push_time(buf, micros_of_day);
    buf.push(b'"');
    Ok(())
}

/// Write `"YYYY-MM-DDTHH:MM:SS[.ffffff]"` for microseconds since 1970-01-01,
/// with a trailing `Z` when the value is an absolute instant in UTC.
pub fn write_timestamp(buf: &mut Vec<u8>, unix_micros: i64, utc: bool) -> Result<(), EngineError> {
    let days = unix_micros.div_euclid(MICROS_PER_DAY);
    let micros_of_day = unix_micros.rem_euclid(MICROS_PER_DAY);
    buf.push(b'"');
    push_date(buf, days)?;
    buf.push(b'T');
    push_time(buf, micros_of_day);
    if utc {
        buf.push(b'Z');
    }
    buf.push(b'"');
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ts(micros: i64, utc: bool) -> String {
        let mut buf = Vec::new();
        write_timestamp(&mut buf, micros, utc).expect("timestamp");
        String::from_utf8(buf).expect("utf8")
    }

    #[test]
    fn converts_known_days() {
        assert_eq!(civil_from_days(0), (1970, 1, 1));
        assert_eq!(civil_from_days(PG_EPOCH_UNIX_DAYS), (2000, 1, 1));
        assert_eq!(civil_from_days(-1), (1969, 12, 31));
        assert_eq!(civil_from_days(19_782), (2024, 2, 29));
        assert_eq!(civil_from_days(-719_162), (1, 1, 1));
        assert_eq!(civil_from_days(2_932_896), (9999, 12, 31));
    }

    #[test]
    fn formats_timestamps_like_the_python_encoder() {
        assert_eq!(ts(0, true), "\"1970-01-01T00:00:00Z\"");
        assert_eq!(ts(1_785_110_400_000_000, true), "\"2026-07-27T00:00:00Z\"");
        assert_eq!(
            ts(1_785_110_400_123_456, true),
            "\"2026-07-27T00:00:00.123456Z\""
        );
        assert_eq!(
            ts(1_785_110_400_000_500, false),
            "\"2026-07-27T00:00:00.000500\""
        );
        assert_eq!(ts(-1, true), "\"1969-12-31T23:59:59.999999Z\"");
    }

    #[test]
    fn formats_dates_and_times() {
        let mut buf = Vec::new();
        write_date(&mut buf, 19_782).expect("date");
        assert_eq!(buf, b"\"2024-02-29\"");

        let mut buf = Vec::new();
        write_time(&mut buf, 45_296_000_000).expect("time");
        assert_eq!(buf, b"\"12:34:56\"");

        let mut buf = Vec::new();
        write_time(&mut buf, 45_296_000_001).expect("time");
        assert_eq!(buf, b"\"12:34:56.000001\"");
    }

    #[test]
    fn rejects_out_of_range_values() {
        let mut buf = Vec::new();
        assert!(write_timestamp(&mut buf, i64::MAX, true).is_err());
        assert!(write_timestamp(&mut buf, i64::MIN, true).is_err());
        assert!(write_date(&mut buf, i64::from(i32::MAX)).is_err());
        assert!(write_time(&mut buf, -1).is_err());
    }
}
