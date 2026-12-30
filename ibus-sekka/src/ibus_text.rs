// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The IBus serialized types ibus-sekka sends: `IBusText`, its
//! `IBusAttrList`, the `IBusAttribute` of the preedit underline and the
//! `IBusLookupTable` of the candidate window
//!
//! An IBus serializable object goes over D-Bus as a structure that starts with
//! its type name and an `a{sv}` of attachments. `IBusText` adds its string and
//! an `IBusAttrList` in a variant: `(sa{sv}sv)`. `IBusAttrList` adds an array
//! of `IBusAttribute` variants: `(sa{sv}av)`. `IBusAttribute` adds its type,
//! value, start index and end index: `(sa{sv}uuuu)`. `IBusLookupTable` adds
//! its page size, cursor position, whether the cursor is shown, whether paging
//! wraps round, its orientation, and its candidates and labels as arrays of
//! `IBusText` variants: `(sa{sv}uubbiavav)`.
//!
//! A non-empty preedit carries one single underline over its whole text (from
//! 0 to its number of characters, i.e. code points), so the user can tell it
//! from committed text. While a word is being registered, the preedit (the
//! word) carries one single underline over the part being typed or converted
//! only, or none. Committed text and an empty preedit carry no attributes.

use std::collections::HashMap;
use zbus::{Structure, Variant};

/// The type name an `IBusText` carries
pub const IBUS_TEXT_TYPE: &str = "IBusText";

/// The type name an `IBusAttrList` carries
pub const IBUS_ATTR_LIST_TYPE: &str = "IBusAttrList";

/// The type name an `IBusAttribute` carries
pub const IBUS_ATTRIBUTE_TYPE: &str = "IBusAttribute";

/// The type name an `IBusLookupTable` carries
pub const IBUS_LOOKUP_TABLE_TYPE: &str = "IBusLookupTable";

/// `IBUS_ORIENTATION_HORIZONTAL` of ibustypes.h
pub const IBUS_ORIENTATION_HORIZONTAL: i32 = 0;

/// `IBUS_ORIENTATION_VERTICAL` of ibustypes.h
pub const IBUS_ORIENTATION_VERTICAL: i32 = 1;

/// `IBUS_ATTR_TYPE_UNDERLINE` of ibusattribute.h
pub const IBUS_ATTR_TYPE_UNDERLINE: u32 = 1;

/// `IBUS_ATTR_UNDERLINE_SINGLE` of ibusattribute.h
pub const IBUS_ATTR_UNDERLINE_SINGLE: u32 = 1;

/// An `IBusAttrList` holding `attributes`: `("IBusAttrList", {}, [<attr>, ...])`
fn attr_list(attributes: Vec<Variant<'static>>) -> Structure<'static> {
    Structure::from((
        IBUS_ATTR_LIST_TYPE,
        HashMap::<String, Variant<'static>>::new(),
        attributes,
    ))
}

/// An empty `IBusAttrList`: `("IBusAttrList", {}, [])`
pub fn empty_attr_list() -> Structure<'static> {
    attr_list(Vec::new())
}

/// A single underline from `start` to `end` (in characters):
/// `("IBusAttribute", {}, 1, 1, start, end)`
pub fn underline_attribute(start: u32, end: u32) -> Structure<'static> {
    Structure::from((
        IBUS_ATTRIBUTE_TYPE,
        HashMap::<String, Variant<'static>>::new(),
        IBUS_ATTR_TYPE_UNDERLINE,
        IBUS_ATTR_UNDERLINE_SINGLE,
        start,
        end,
    ))
}

/// `text` with the attribute list `attrs` as the variant an `IBusText`
/// argument takes: `("IBusText", {}, text, <attrs>)`
fn text_with_attrs(text: &str, attrs: Structure<'static>) -> Variant<'static> {
    Variant::new(Structure::from((
        IBUS_TEXT_TYPE,
        HashMap::<String, Variant<'static>>::new(),
        text.to_owned(),
        Variant::new(attrs),
    )))
}

/// `text` as an `IBusText` with no attributes, in the variant the `text`
/// argument of `CommitText` takes:
/// `("IBusText", {}, text, <("IBusAttrList", {}, [])>)`
pub fn ibus_text(text: &str) -> Variant<'static> {
    text_with_attrs(text, empty_attr_list())
}

/// The underline span `[0, number of characters)` (code points) of a whole
/// preedit `text`, the one a preedit carries outside a registration; `None`
/// for an empty text, which carries no attributes
pub fn whole_underline(text: &str) -> Option<(u32, u32)> {
    if text.is_empty() {
        return None;
    }
    // A preedit longer than u32::MAX characters cannot exist; saturate anyway.
    Some((0, u32::try_from(text.chars().count()).unwrap_or(u32::MAX)))
}

/// The preedit `text` as an `IBusText`, in the variant the `text` argument of
/// `UpdatePreeditText` takes, with one single underline over the characters
/// `[start, end)` of `underline`; no attributes when `underline` is `None` or
/// an empty span
pub fn preedit_ibus_text_with_underline(
    text: &str,
    underline: Option<(u32, u32)>,
) -> Variant<'static> {
    match underline {
        Some((start, end)) if start < end => {
            let underline = Variant::new(underline_attribute(start, end));
            text_with_attrs(text, attr_list(vec![underline]))
        }
        _ => ibus_text(text),
    }
}

/// The values of an `IBusLookupTable`
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LookupTable {
    /// How many candidates a page holds
    pub page_size: u32,
    /// The position of the cursor among `candidates`
    pub cursor_pos: u32,
    /// Whether the cursor is shown
    pub cursor_visible: bool,
    /// Whether moving past the last candidate wraps round to the first
    pub round: bool,
    /// `IBUS_ORIENTATION_*` of ibustypes.h
    pub orientation: i32,
    /// The candidates, in order
    pub candidates: Vec<String>,
    /// The label of each candidate, in the same order
    pub labels: Vec<String>,
}

/// `table` as the variant the `table` argument of `UpdateLookupTable` takes:
/// `("IBusLookupTable", {}, page_size, cursor_pos, cursor_visible, round,
/// orientation, [<IBusText>, ...], [<IBusText>, ...])`, each candidate and
/// label an `IBusText` with no attributes
pub fn ibus_lookup_table(table: &LookupTable) -> Variant<'static> {
    let texts = |items: &[String]| items.iter().map(|s| ibus_text(s)).collect::<Vec<_>>();
    Variant::new(Structure::from((
        IBUS_LOOKUP_TABLE_TYPE,
        HashMap::<String, Variant<'static>>::new(),
        table.page_size,
        table.cursor_pos,
        table.cursor_visible,
        table.round,
        table.orientation,
        texts(&table.candidates),
        texts(&table.labels),
    )))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The D-Bus signature of a serialized `IBusText`
    const IBUS_TEXT_SIGNATURE: &str = "(sa{sv}sv)";

    /// The D-Bus signature of a serialized `IBusLookupTable`
    const IBUS_LOOKUP_TABLE_SIGNATURE: &str = "(sa{sv}uubbiavav)";

    /// The D-Bus signature of a serialized `IBusAttrList`
    const IBUS_ATTR_LIST_SIGNATURE: &str = "(sa{sv}av)";

    fn fields(value: &Variant<'_>) -> Vec<Variant<'static>> {
        match value {
            Variant::Structure(s) => s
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
        assert_eq!(f[0], Variant::from(IBUS_TEXT_TYPE));
        assert_eq!(f[0], Variant::from("IBusText"));
        assert_eq!(f[1].value_signature().to_string(), "a{sv}");
        match &f[1] {
            Variant::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        assert_eq!(f[2], Variant::from("漢字"));
        let inner = match &f[3] {
            Variant::Variant(inner) => inner,
            other => panic!("the attribute list is not a variant: {other:?}"),
        };
        assert_eq!(
            inner.value_signature().to_string(),
            IBUS_ATTR_LIST_SIGNATURE
        );
    }

    #[test]
    fn attr_list_is_empty_with_the_ibus_signature() {
        let value = Variant::new(empty_attr_list());
        assert_eq!(value.value_signature().to_string(), "(sa{sv}av)");
        let f = fields(&value);
        assert_eq!(f.len(), 3);
        assert_eq!(f[0], Variant::from("IBusAttrList"));
        assert_eq!(f[0], Variant::from(IBUS_ATTR_LIST_TYPE));
        match &f[1] {
            Variant::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        match &f[2] {
            Variant::Array(a) => {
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
        assert_eq!(fields(&value)[2], Variant::from(""));
    }

    /// The attribute variants of the `IBusAttrList` inside an `IBusText`
    fn attributes(text: &Variant<'_>) -> Vec<Variant<'static>> {
        let f = fields(text);
        assert_eq!(f.len(), 4);
        let list = match &f[3] {
            Variant::Variant(inner) => inner.try_to_owned().unwrap().into(),
            other => panic!("the attribute list is not a variant: {other:?}"),
        };
        let list_fields = fields(&list);
        assert_eq!(list_fields[0], Variant::from(IBUS_ATTR_LIST_TYPE));
        match &list_fields[2] {
            Variant::Array(a) => {
                assert_eq!(a.signature().to_string(), "av");
                a.iter().map(|v| v.try_to_owned().unwrap().into()).collect()
            }
            other => panic!("not an array: {other:?}"),
        }
    }

    /// The structure inside one attribute variant
    fn attribute_structure(attr: &Variant<'_>) -> Variant<'static> {
        match attr {
            Variant::Variant(inner) => inner.try_to_owned().unwrap().into(),
            Variant::Structure(_) => attr.try_to_owned().unwrap().into(),
            other => panic!("not an attribute: {other:?}"),
        }
    }

    /// The preedit `text` underlined as a whole
    fn preedit_ibus_text(text: &str) -> Variant<'static> {
        preedit_ibus_text_with_underline(text, whole_underline(text))
    }

    fn assert_single_underline(text: &str, end: u32) {
        let value = preedit_ibus_text(text);
        assert_eq!(value.value_signature().to_string(), IBUS_TEXT_SIGNATURE);
        assert_eq!(fields(&value)[2], Variant::from(text));
        let attrs = attributes(&value);
        assert_eq!(attrs.len(), 1, "exactly one attribute: {attrs:?}");
        let attr = attribute_structure(&attrs[0]);
        assert_eq!(attr.value_signature().to_string(), "(sa{sv}uuuu)");
        let f = fields(&attr);
        assert_eq!(f.len(), 6);
        assert_eq!(f[0], Variant::from("IBusAttribute"));
        match &f[1] {
            Variant::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        assert_eq!(f[2], Variant::from(1u32), "type: underline");
        assert_eq!(f[3], Variant::from(1u32), "value: single");
        assert_eq!(f[4], Variant::from(0u32), "start index");
        assert_eq!(f[5], Variant::from(end), "end index");
    }

    #[test]
    fn preedit_kanji_has_one_single_underline_to_2() {
        assert_single_underline("漢字", 2);
    }

    #[test]
    fn preedit_romaji_has_one_single_underline_to_4() {
        assert_single_underline("kanj", 4);
    }

    /// The `(type, value, start, end)` of each attribute of `text`
    fn spans(text: &Variant<'_>) -> Vec<(u32, u32, u32, u32)> {
        attributes(text)
            .iter()
            .map(|attr| {
                let f = fields(&attribute_structure(attr));
                let n = |v: &Variant<'_>| match v {
                    Variant::U32(n) => *n,
                    other => panic!("not a u32: {other:?}"),
                };
                (n(&f[2]), n(&f[3]), n(&f[4]), n(&f[5]))
            })
            .collect()
    }

    #[test]
    fn a_span_underlines_only_its_characters() {
        // The registered word 石Bi: only "Bi" (characters 1 to 3) is underlined.
        let value = preedit_ibus_text_with_underline("石Bi", Some((1, 3)));
        assert_eq!(value.value_signature().to_string(), IBUS_TEXT_SIGNATURE);
        assert_eq!(fields(&value)[2], Variant::from("石Bi"));
        assert_eq!(spans(&value), vec![(1, 1, 1, 3)]);
        let value = preedit_ibus_text_with_underline("Ka石火", Some((0, 2)));
        assert_eq!(spans(&value), vec![(1, 1, 0, 2)]);
    }

    #[test]
    fn no_span_or_an_empty_span_has_no_attributes() {
        assert!(spans(&preedit_ibus_text_with_underline("石火", None)).is_empty());
        assert!(spans(&preedit_ibus_text_with_underline("石火", Some((2, 2)))).is_empty());
        assert!(spans(&preedit_ibus_text_with_underline("石火", Some((2, 1)))).is_empty());
    }

    #[test]
    fn the_whole_underline_spans_every_character() {
        assert_eq!(whole_underline("漢字"), Some((0, 2)));
        assert_eq!(whole_underline(""), None);
        assert_eq!(
            spans(&preedit_ibus_text("漢字")),
            spans(&preedit_ibus_text_with_underline("漢字", Some((0, 2))))
        );
    }

    #[test]
    fn empty_preedit_has_no_attributes() {
        let value = preedit_ibus_text("");
        assert_eq!(value.value_signature().to_string(), IBUS_TEXT_SIGNATURE);
        assert!(attributes(&value).is_empty());
    }

    #[test]
    fn committed_text_has_no_attributes() {
        assert!(attributes(&ibus_text("漢字")).is_empty());
        assert!(attributes(&ibus_text("kanj")).is_empty());
    }

    /// The text of each `IBusText` variant in the array `value`
    fn texts_of(value: &Variant<'_>) -> Vec<String> {
        match value {
            Variant::Array(a) => {
                assert_eq!(a.signature().to_string(), "av");
                a.iter()
                    .map(|v| {
                        let text: Variant<'static> = match v {
                            Variant::Variant(inner) => inner.try_to_owned().unwrap().into(),
                            other => panic!("not a variant: {other:?}"),
                        };
                        assert_eq!(text.value_signature().to_string(), IBUS_TEXT_SIGNATURE);
                        assert!(attributes(&text).is_empty());
                        match &fields(&text)[2] {
                            Variant::Str(s) => s.to_string(),
                            other => panic!("not a string: {other:?}"),
                        }
                    })
                    .collect()
            }
            other => panic!("not an array: {other:?}"),
        }
    }

    #[test]
    fn lookup_table_has_the_ibus_signature_and_values() {
        let table = LookupTable {
            page_size: 7,
            cursor_pos: 1,
            cursor_visible: true,
            round: false,
            orientation: IBUS_ORIENTATION_VERTICAL,
            candidates: vec!["漢字".into(), "感じ".into()],
            labels: vec!["a. ".into(), "s. ".into()],
        };
        let value = ibus_lookup_table(&table);
        assert_eq!(value.value_signature().to_string(), "(sa{sv}uubbiavav)");
        assert_eq!(IBUS_LOOKUP_TABLE_SIGNATURE, "(sa{sv}uubbiavav)");
        let f = fields(&value);
        assert_eq!(f.len(), 9);
        assert_eq!(f[0], Variant::from("IBusLookupTable"));
        match &f[1] {
            Variant::Dict(d) => assert_eq!(d.iter().count(), 0),
            other => panic!("not a dict: {other:?}"),
        }
        assert_eq!(f[2], Variant::from(7u32), "page size");
        assert_eq!(f[3], Variant::from(1u32), "cursor position");
        assert_eq!(f[4], Variant::from(true), "cursor visible");
        assert_eq!(f[5], Variant::from(false), "round");
        assert_eq!(f[6], Variant::from(1i32), "orientation: vertical");
        assert_eq!(texts_of(&f[7]), vec!["漢字", "感じ"]);
        assert_eq!(texts_of(&f[8]), vec!["a. ", "s. "]);
    }

    #[test]
    fn empty_lookup_table_keeps_the_same_shape() {
        let table = LookupTable {
            page_size: 7,
            cursor_pos: 0,
            cursor_visible: true,
            round: false,
            orientation: IBUS_ORIENTATION_VERTICAL,
            candidates: Vec::new(),
            labels: Vec::new(),
        };
        let value = ibus_lookup_table(&table);
        assert_eq!(
            value.value_signature().to_string(),
            IBUS_LOOKUP_TABLE_SIGNATURE
        );
        let f = fields(&value);
        assert!(texts_of(&f[7]).is_empty());
        assert!(texts_of(&f[8]).is_empty());
    }
}
