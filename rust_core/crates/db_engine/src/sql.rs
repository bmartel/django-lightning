use crate::error::EngineError;

/// Placeholder syntax of the target backend.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Placeholder {
    /// `$1`, `$2`, ... (PostgreSQL).
    Numbered,
    /// `?` (SQLite).
    Question,
}

/// Rewrite Django's `format`-style SQL into the backend's native placeholders.
///
/// Django's SQL compiler emits `%s` for every bind parameter and escapes literal
/// percent signs as `%%`. Any other `%` sequence means the SQL did not come from
/// the compiler, so it is rejected rather than guessed at.
///
/// Returns the rewritten SQL and the number of placeholders found.
pub fn rewrite_placeholders(sql: &str, style: Placeholder) -> Result<(String, usize), EngineError> {
    let bytes = sql.as_bytes();
    let mut out = String::with_capacity(sql.len() + 16);
    let mut count = 0usize;
    let mut start = 0usize;
    let mut i = 0usize;

    while i < bytes.len() {
        if bytes[i] != b'%' {
            i += 1;
            continue;
        }
        // `%` is ASCII, so `start..i` always falls on a char boundary.
        out.push_str(&sql[start..i]);
        match bytes.get(i + 1) {
            Some(b's') => {
                count += 1;
                match style {
                    Placeholder::Numbered => {
                        out.push('$');
                        out.push_str(itoa::Buffer::new().format(count));
                    }
                    Placeholder::Question => out.push('?'),
                }
            }
            Some(b'%') => out.push('%'),
            _ => {
                return Err(EngineError::unsupported(
                    "SQL contains a '%' that is neither a '%s' placeholder nor an escaped '%%'",
                ));
            }
        }
        i += 2;
        start = i;
    }
    out.push_str(&sql[start..]);
    Ok((out, count))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn numbers_placeholders_for_postgres() {
        let (sql, n) = rewrite_placeholders(
            r#"SELECT "a" FROM "t" WHERE "a" > %s AND "b" = %s LIMIT 5"#,
            Placeholder::Numbered,
        )
        .expect("rewrite");
        assert_eq!(
            sql,
            r#"SELECT "a" FROM "t" WHERE "a" > $1 AND "b" = $2 LIMIT 5"#
        );
        assert_eq!(n, 2);
    }

    #[test]
    fn uses_question_marks_for_sqlite() {
        let (sql, n) =
            rewrite_placeholders("SELECT 1 WHERE x = %s OR y = %s", Placeholder::Question)
                .expect("rewrite");
        assert_eq!(sql, "SELECT 1 WHERE x = ? OR y = ?");
        assert_eq!(n, 2);
    }

    #[test]
    fn unescapes_literal_percent() {
        let (sql, n) = rewrite_placeholders(
            "SELECT 1 WHERE name LIKE %s ESCAPE '\\' AND note = '100%%'",
            Placeholder::Numbered,
        )
        .expect("rewrite");
        assert_eq!(
            sql,
            "SELECT 1 WHERE name LIKE $1 ESCAPE '\\' AND note = '100%'"
        );
        assert_eq!(n, 1);
    }

    #[test]
    fn rejects_stray_percent() {
        assert!(rewrite_placeholders("SELECT 5 % 2", Placeholder::Numbered).is_err());
        assert!(rewrite_placeholders("SELECT 1 WHERE a = %", Placeholder::Numbered).is_err());
        assert!(rewrite_placeholders("SELECT %(name)s", Placeholder::Question).is_err());
    }

    #[test]
    fn preserves_multibyte_text() {
        let (sql, n) = rewrite_placeholders("SELECT 'héllo ✓' WHERE a = %s", Placeholder::Numbered)
            .expect("rewrite");
        assert_eq!(sql, "SELECT 'héllo ✓' WHERE a = $1");
        assert_eq!(n, 1);
    }
}
