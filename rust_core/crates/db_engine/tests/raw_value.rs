use serde::Deserialize;
use serde_json::{Map, Value, value::RawValue};

#[test]
fn raw_value_from_map_must_be_one_json_value() {
    for raw in [r#"1,"role":"admin""#, "1\n2", "not json"] {
        let mut map = Map::new();
        map.insert(
            "$serde_json::private::RawValue".into(),
            Value::String(raw.into()),
        );
        assert!(<&RawValue>::deserialize(&map).is_err());
        assert!(Box::<RawValue>::deserialize(&map).is_err());
    }

    let mut map = Map::new();
    map.insert(
        "$serde_json::private::RawValue".into(),
        Value::String(r#"{"role":"user"}"#.into()),
    );
    assert_eq!(
        <&RawValue>::deserialize(&map).expect("valid JSON").get(),
        r#"{"role":"user"}"#
    );
    assert_eq!(
        Box::<RawValue>::deserialize(&map)
            .expect("valid JSON")
            .get(),
        r#"{"role":"user"}"#
    );
}
