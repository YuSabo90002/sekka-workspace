// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The IBus serialized types ibus-sekka sends: `IBusText` and its empty
//! `IBusAttrList`
//!
//! An IBus serializable object goes over D-Bus as a structure that starts with
//! its type name and an `a{sv}` of attachments. `IBusText` adds its string and
//! an `IBusAttrList` in a variant: `(sa{sv}sv)`. `IBusAttrList` adds an array
//! of `IBusAttribute` variants: `(sa{sv}av)`. M029 sends no attributes (no
//! underline), so the list is always empty.

use std::collections::HashMap;
use zbus::zvariant::{Structure, Value};

/// The type name an `IBusText` carries
pub const IBUS_TEXT_TYPE: &str = "IBusText";

/// The type name an `IBusAttrList` carries
pub const IBUS_ATTR_LIST_TYPE: &str = "IBusAttrList";

/// An empty `IBusAttrList`: `("IBusAttrList", {}, [])`
pub fn empty_attr_list() -> Structure<'static> {
    Structure::from((
        IBUS_ATTR_LIST_TYPE,
        HashMap::<String, Value<'static>>::new(),
        Vec::<Value<'static>>::new(),
    ))
}

/// `text` as an `IBusText` with no attributes, in the variant the `text`
/// argument of `CommitText` and `UpdatePreeditText` takes:
/// `("IBusText", {}, text, <("IBusAttrList", {}, [])>)`
pub fn ibus_text(text: &str) -> Value<'static> {
    Value::new(Structure::from((
        IBUS_TEXT_TYPE,
        HashMap::<String, Value<'static>>::new(),
        text.to_owned(),
        Value::new(empty_attr_list()),
    )))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The D-Bus signature of a serialized `IBusText`
    const IBUS_TEXT_SIGNATURE: &str = "(sa{sv}sv)";

    /// The D-Bus signature of a serialized `IBusAttrList`
    const IBUS_ATTR_LIST_SIGNATURE: &str = "(sa{sv}av)";

    fn fields(value: &Value<'_>) -> Vec<Value<'static>> {
        match value {
            Value::Structure(s) => s
                .fields()
                .iter()
                .map(|f| f.try_to_owned().unwrap().into())
                .collect(),
            other => panic!("not a structure: {other:?}"),
        }
    }

    #[test]
    fn ibus_text_has_the_ibus_signature() {
        let value = ibus_text("漢字");
        assert_eq!(value.value_signature().to_string(), IBUS_TEXT_SIGNATURE);
        assert_eq!(IBUS_TEXT_SIGNATURE, "(sa{sv}sv)");
    }

    #[test]
    fn ibus_text_holds_type_name_attachments_text_and_attr_list() {
        let value = ibus_text("漢字");
        let f = fields(&value);
        assert_eq!(f.len(), 4);
        assert_eq!(f[0], Value::from(IBUS_TEXT_TYPE));
        assert_eq!(f[0], Value::from("IBusText"));
        assert_eq!(f[1].value_signature().to_string(), "a{sv}");
        match &f[1] {
            Value::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        assert_eq!(f[2], Value::from("漢字"));
        let inner = match &f[3] {
            Value::Value(inner) => inner,
            other => panic!("the attribute list is not a variant: {other:?}"),
        };
        assert_eq!(
            inner.value_signature().to_string(),
            IBUS_ATTR_LIST_SIGNATURE
        );
    }

    #[test]
    fn attr_list_is_empty_with_the_ibus_signature() {
        let value = Value::new(empty_attr_list());
        assert_eq!(value.value_signature().to_string(), "(sa{sv}av)");
        let f = fields(&value);
        assert_eq!(f.len(), 3);
        assert_eq!(f[0], Value::from("IBusAttrList"));
        assert_eq!(f[0], Value::from(IBUS_ATTR_LIST_TYPE));
        match &f[1] {
            Value::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        match &f[2] {
            Value::Array(a) => {
                assert_eq!(a.signature().to_string(), "av");
                assert!(a.is_empty());
            }
            other => panic!("not an array: {other:?}"),
        }
    }

    #[test]
    fn empty_text_keeps_the_same_shape() {
        let value = ibus_text("");
        assert_eq!(value.value_signature().to_string(), "(sa{sv}sv)");
        assert_eq!(fields(&value)[2], Value::from(""));
    }
}
