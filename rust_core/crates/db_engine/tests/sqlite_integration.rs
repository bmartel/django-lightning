//! End-to-end checks of the engine against a real SQLite file.

use std::str::FromStr;
use std::time::Duration;

use db_engine::{Column, EngineError, Kind, Param, QuerySpec, Shape, execute, get_pool};
use sqlx::sqlite::{SqliteConnectOptions, SqliteConnection};
use sqlx::{ConnectOptions, Connection, Executor};

async fn seeded_database() -> (tempfile::TempDir, String) {
    let dir = tempfile::tempdir().expect("tempdir");
    let path = dir.path().join("engine.sqlite3");
    let url = format!("sqlite://{}", path.display());

    let mut conn: SqliteConnection = SqliteConnectOptions::from_str(&url)
        .expect("options")
        .create_if_missing(true)
        .connect()
        .await
        .expect("connect");
    conn.execute(
        r#"
        CREATE TABLE "widget" (
            "id" integer PRIMARY KEY AUTOINCREMENT,
            "name" varchar(100) NOT NULL,
            "is_active" bool NOT NULL,
            "price" decimal NOT NULL,
            "rating" real NULL,
            "created_at" datetime NOT NULL,
            "public_id" char(32) NOT NULL,
            "meta" text NOT NULL,
            "blob" blob NULL
        );
        INSERT INTO "widget" ("name","is_active","price","rating","created_at","public_id","meta","blob") VALUES
            ('alpha "one"', 1, 12.5, 4.25, '2026-07-27 12:00:00', '019a2b3c4d5e7f8091a2b3c4d5e6f708', '{"tags": ["a", "b"]}', x'666f6f'),
            ('beta', 0, 3, NULL, '2026-07-28 08:30:00.250000', '019a2b3c4d5e7f8091a2b3c4d5e6f709', '{}', NULL),
            ('gamma ✓', 1, 0.1, 5.0, '2026-07-29 00:00:00', '019a2b3c4d5e7f8091a2b3c4d5e6f70a', '[1, 2]', NULL);
        "#,
    )
    .await
    .expect("seed");
    conn.close().await.expect("close");
    (dir, url)
}

fn widget_columns() -> Vec<Column> {
    vec![
        Column::new("id", Kind::Int),
        Column::new("name", Kind::Str),
        Column::new("is_active", Kind::Bool),
        Column::new("price", Kind::Decimal { scale: Some(2) }),
        Column::new("rating", Kind::Float),
        Column::new("created_at", Kind::DateTime),
        Column::new("public_id", Kind::Uuid),
        Column::new("meta", Kind::Json),
        Column::new("blob", Kind::Bytes),
    ]
}

const SELECT: &str = r#"SELECT "id","name","is_active","price","rating","created_at","public_id","meta","blob" FROM "widget""#;

fn spec(sql: String, params: Vec<Param>, shape: Shape) -> QuerySpec {
    QuerySpec {
        sql,
        params,
        columns: widget_columns(),
        shape,
        cursor_column: Some(0),
        utc: true,
        persistent: true,
        timeout: Some(Duration::from_secs(5)),
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn renders_rows_as_typed_json() {
    let (_dir, url) = seeded_database().await;
    let pool = get_pool(&url).expect("pool");

    let out = execute(
        &pool,
        &spec(format!(r#"{SELECT} ORDER BY "id""#), vec![], Shape::Many),
    )
    .await
    .expect("execute");
    assert_eq!(out.rows, 3);
    assert_eq!(out.cursor.as_deref(), Some(b"3".as_slice()));

    let rows: serde_json::Value = serde_json::from_slice(&out.json).expect("valid json");
    assert_eq!(
        rows[0],
        serde_json::json!({
            "id": 1,
            "name": "alpha \"one\"",
            "is_active": true,
            "price": "12.50",
            "rating": 4.25,
            "created_at": "2026-07-27T12:00:00Z",
            "public_id": "019a2b3c-4d5e-7f80-91a2-b3c4d5e6f708",
            "meta": {"tags": ["a", "b"]},
            "blob": "Zm9v",
        })
    );
    assert_eq!(rows[1]["is_active"], false);
    assert_eq!(rows[1]["price"], "3.00");
    assert_eq!(rows[1]["rating"], serde_json::Value::Null);
    assert_eq!(rows[1]["created_at"], "2026-07-28T08:30:00.250000Z");
    assert_eq!(rows[2]["name"], "gamma ✓");
    assert_eq!(rows[2]["price"], "0.10");
    assert_eq!(rows[2]["meta"], serde_json::json!([1, 2]));
}

#[tokio::test(flavor = "multi_thread")]
async fn binds_parameters_instead_of_interpolating() {
    let (_dir, url) = seeded_database().await;
    let pool = get_pool(&url).expect("pool");

    let sql = format!(r#"{SELECT} WHERE "id" > %s AND "is_active" = %s ORDER BY "id" LIMIT 10"#);
    let out = execute(
        &pool,
        &spec(sql, vec![Param::Int(1), Param::Bool(true)], Shape::Many),
    )
    .await
    .expect("execute");
    assert_eq!(out.rows, 1);
    assert_eq!(out.cursor.as_deref(), Some(b"3".as_slice()));

    // A hostile value is matched literally and never executed as SQL.
    let sql = format!(r#"{SELECT} WHERE "name" = %s"#);
    let hostile = Param::Text(r#"x'; DROP TABLE "widget"; --"#.to_string());
    let out = execute(&pool, &spec(sql, vec![hostile], Shape::Many))
        .await
        .expect("execute");
    assert_eq!(out.rows, 0);
    assert_eq!(out.json, b"[]");
    assert_eq!(out.cursor, None);

    let out = execute(
        &pool,
        &spec(format!("{SELECT} LIMIT 1"), vec![], Shape::Many),
    )
    .await
    .expect("table still exists");
    assert_eq!(out.rows, 1);
}

#[tokio::test(flavor = "multi_thread")]
async fn single_row_shape_returns_an_object_or_null() {
    let (_dir, url) = seeded_database().await;
    let pool = get_pool(&url).expect("pool");

    let sql = format!(r#"{SELECT} WHERE "id" = %s"#);
    let found = execute(&pool, &spec(sql.clone(), vec![Param::Int(2)], Shape::One))
        .await
        .expect("execute");
    assert_eq!(found.rows, 1);
    let row: serde_json::Value = serde_json::from_slice(&found.json).expect("valid json");
    assert_eq!(row["name"], "beta");

    let missing = execute(&pool, &spec(sql, vec![Param::Int(999)], Shape::One))
        .await
        .expect("execute");
    assert_eq!(missing.rows, 0);
    assert_eq!(missing.json, b"null");
}

#[tokio::test(flavor = "multi_thread")]
async fn rejects_mismatched_specs_and_writes() {
    let (_dir, url) = seeded_database().await;
    let pool = get_pool(&url).expect("pool");

    // Placeholder/parameter count mismatch is caught before touching the database.
    let sql = format!(r#"{SELECT} WHERE "id" = %s"#);
    let err = execute(&pool, &spec(sql, vec![], Shape::Many))
        .await
        .expect_err("mismatch");
    assert!(matches!(err, EngineError::Unsupported(_)), "{err}");

    // Declared columns must match what the query returns.
    let mut narrow = spec(SELECT.to_string(), vec![], Shape::Many);
    narrow.columns.truncate(2);
    narrow.cursor_column = None;
    let err = execute(&pool, &narrow).await.expect_err("column mismatch");
    assert!(matches!(err, EngineError::Decode(_)), "{err}");

    // The pool is opened read-only: a write statement cannot modify the database.
    let mut write = spec(r#"DELETE FROM "widget""#.to_string(), vec![], Shape::Many);
    write.columns.clear();
    write.cursor_column = None;
    let err = execute(&pool, &write).await.expect_err("read-only");
    assert!(matches!(err, EngineError::Database { .. }), "{err}");
}

#[tokio::test(flavor = "multi_thread")]
async fn missing_database_file_is_an_error_not_an_empty_database() {
    let dir = tempfile::tempdir().expect("tempdir");
    let url = format!("sqlite://{}", dir.path().join("absent.sqlite3").display());
    let pool = get_pool(&url).expect("lazy pool");
    let err = execute(&pool, &spec("SELECT 1".to_string(), vec![], Shape::Many))
        .await
        .expect_err("missing file");
    assert!(
        matches!(err, EngineError::Database { .. } | EngineError::Pool(_)),
        "{err}"
    );
    assert!(!dir.path().join("absent.sqlite3").exists());
}
