//! # sekka - 日本語入力変換ライブラリ
//!
//! Sekka（石火）は日本語入力変換ライブラリである。
//! ローマ字入力からかな漢字変換を行い、C ABIを通じて
//! fcitx5等の入力フレームワークと統合する。

pub mod candidate;
pub mod capi;
pub mod context;
pub mod conversion;
pub mod dictionary;
pub mod fuzzy;
pub mod kana_romaji;
pub mod romaji;
pub mod roman_index;
pub mod symspell;
