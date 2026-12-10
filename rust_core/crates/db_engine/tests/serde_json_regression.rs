#[test]
fn nested_raw_value_markers_are_rejected() {
    let mut nested = "1".to_owned();
    for _ in 0..2 {
        let text = format!("{}{}{}", "[".repeat(120), nested, "]".repeat(120));
        let quoted = serde_json::to_string(&text).expect("string serializes");
        nested = format!(r#"{{"$serde_json::private::RawValue":{quoted}}}"#);
    }

    assert!(serde_json::from_str::<serde_json::Value>(&nested).is_err());
}
