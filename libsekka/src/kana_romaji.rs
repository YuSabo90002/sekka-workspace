//! かな → 正準ヘボンローマ字変換
//!
//! 本家 kiyoka/sekka `emacs/sekka-jarowinkler.el` の
//! `sekka-jarowinkler--kana-to-hepburn-alist` と `sekka-jarowinkler-hiragana->roman`
//! を移植した一方向変換。ローマ字索引の構築（ビルド時）専用で、
//! `romaji.rs`（ローマ字→かな、複数綴りを受け入れる入力側の多対一写像）とは別物である。

use std::collections::HashMap;
use std::sync::OnceLock;

/// ひらがな → Hepburn ローマ字の正準マッピング（1段階）。
///
/// Source: <https://raw.githubusercontent.com/kiyoka/sekka/master/emacs/sekka-jarowinkler.el>
/// （2026-09-23取得、104-157行 `sekka-jarowinkler--kana-to-hepburn-alist` を全文転記。
/// 自己流の追加・変更・省略は行っていない。「ん」「っ」は本家表に無く、
/// `kana_to_hepburn` 側の専用ロジックで処理する）
pub const KANA_TO_HEPBURN: &[(&str, &str)] = &[
    // 小書き
    ("ぁ", "a"),
    ("ぃ", "i"),
    ("ぅ", "u"),
    ("ぇ", "e"),
    ("ぉ", "o"),
    ("ゃ", "ya"),
    ("ゅ", "yu"),
    ("ょ", "yo"),
    ("ゎ", "wa"),
    // あ行
    ("あ", "a"),
    ("い", "i"),
    ("う", "u"),
    ("え", "e"),
    ("お", "o"),
    // か行
    ("か", "ka"),
    ("き", "ki"),
    ("く", "ku"),
    ("け", "ke"),
    ("こ", "ko"),
    ("きゃ", "kya"),
    ("きゅ", "kyu"),
    ("きょ", "kyo"),
    ("きぇ", "kye"),
    // が行
    ("が", "ga"),
    ("ぎ", "gi"),
    ("ぐ", "gu"),
    ("げ", "ge"),
    ("ご", "go"),
    ("ぎゃ", "gya"),
    ("ぎゅ", "gyu"),
    ("ぎょ", "gyo"),
    ("ぎぇ", "gye"),
    // さ行
    ("さ", "sa"),
    ("し", "shi"),
    ("す", "su"),
    ("せ", "se"),
    ("そ", "so"),
    ("しゃ", "sha"),
    ("しゅ", "shu"),
    ("しょ", "sho"),
    ("しぇ", "she"),
    // ざ行
    ("ざ", "za"),
    ("じ", "ji"),
    ("ず", "zu"),
    ("ぜ", "ze"),
    ("ぞ", "zo"),
    ("じゃ", "ja"),
    ("じゅ", "ju"),
    ("じょ", "jo"),
    ("じぇ", "je"),
    // た行
    ("た", "ta"),
    ("ち", "chi"),
    ("つ", "tsu"),
    ("て", "te"),
    ("と", "to"),
    ("ちゃ", "cha"),
    ("ちゅ", "chu"),
    ("ちょ", "cho"),
    ("ちぇ", "che"),
    ("てぃ", "ti"),
    ("とぅ", "tu"),
    // だ行
    ("だ", "da"),
    ("ぢ", "ji"),
    ("づ", "zu"),
    ("で", "de"),
    ("ど", "do"),
    ("でぃ", "di"),
    ("どぅ", "du"),
    // な行
    ("な", "na"),
    ("に", "ni"),
    ("ぬ", "nu"),
    ("ね", "ne"),
    ("の", "no"),
    ("にゃ", "nya"),
    ("にゅ", "nyu"),
    ("にょ", "nyo"),
    ("にぇ", "nye"),
    // は行
    ("は", "ha"),
    ("ひ", "hi"),
    ("ふ", "fu"),
    ("へ", "he"),
    ("ほ", "ho"),
    ("ひゃ", "hya"),
    ("ひゅ", "hyu"),
    ("ひょ", "hyo"),
    ("ひぇ", "hye"),
    ("ふぁ", "fa"),
    ("ふぃ", "fi"),
    ("ふぇ", "fe"),
    ("ふぉ", "fo"),
    // ば行
    ("ば", "ba"),
    ("び", "bi"),
    ("ぶ", "bu"),
    ("べ", "be"),
    ("ぼ", "bo"),
    ("びゃ", "bya"),
    ("びゅ", "byu"),
    ("びょ", "byo"),
    ("びぇ", "bye"),
    // ぱ行
    ("ぱ", "pa"),
    ("ぴ", "pi"),
    ("ぷ", "pu"),
    ("ぺ", "pe"),
    ("ぽ", "po"),
    ("ぴゃ", "pya"),
    ("ぴゅ", "pyu"),
    ("ぴょ", "pyo"),
    ("ぴぇ", "pye"),
    // ま行
    ("ま", "ma"),
    ("み", "mi"),
    ("む", "mu"),
    ("め", "me"),
    ("も", "mo"),
    ("みゃ", "mya"),
    ("みゅ", "myu"),
    ("みょ", "myo"),
    ("みぇ", "mye"),
    // や行
    ("や", "ya"),
    ("ゆ", "yu"),
    ("よ", "yo"),
    // ら行
    ("ら", "ra"),
    ("り", "ri"),
    ("る", "ru"),
    ("れ", "re"),
    ("ろ", "ro"),
    ("りゃ", "rya"),
    ("りゅ", "ryu"),
    ("りょ", "ryo"),
    ("りぇ", "rye"),
    // わ行
    ("わ", "wa"),
    ("ゐ", "wi"),
    ("ゑ", "we"),
    ("を", "wo"),
    // ヴ行
    ("う゛", "vu"),
    ("う゛ぁ", "va"),
    ("う゛ぃ", "vi"),
    ("う゛ぇ", "ve"),
    ("う゛ぉ", "vo"),
    // 長音・その他
    ("ー", "-"),
];

/// `KANA_TO_HEPBURN` を1回だけhash化した検索テーブル。
fn kana_hash() -> &'static HashMap<&'static str, &'static str> {
    static HASH: OnceLock<HashMap<&'static str, &'static str>> = OnceLock::new();
    HASH.get_or_init(|| KANA_TO_HEPBURN.iter().copied().collect())
}

/// 本家 `sekka-jarowinkler-hiragana->roman` の移植。
///
/// 「ん」は単独で`n`、「っ」は次のかなのローマ字の先頭子音を重ねる
/// （次が`ch`始まりのときだけ`t`を重ねる。「まっちゃ」は`ccha`ではなく`matcha`）。
/// 2文字の組み合わせ（拗音・「う゛ぁ」等）を1文字より優先して試す。
/// どちらにも当たらない文字はそのまま出力へ送る（非ひらがな混入時のフォールバック）。
pub fn kana_to_hepburn(hiragana: &str) -> String {
    let h = kana_hash();
    let chars: Vec<char> = hiragana.chars().collect();
    let len = chars.len();
    let mut pos = 0usize;
    let mut result = String::new();
    let mut pending_sokuon = false;

    while pos < len {
        let c1 = chars[pos];

        if c1 == 'ん' {
            result.push('n');
            pos += 1;
            continue;
        }
        if c1 == 'っ' {
            pending_sokuon = true;
            pos += 1;
            continue;
        }

        let remain = len - pos;
        let s2 = if remain >= 2 {
            Some(chars[pos..pos + 2].iter().collect::<String>())
        } else {
            None
        };
        let m2 = s2.as_deref().and_then(|s| h.get(s).copied());

        if let Some(m2) = m2 {
            if pending_sokuon {
                if m2.starts_with("ch") {
                    result.push('t');
                } else {
                    result.push_str(&m2[..1]);
                }
                pending_sokuon = false;
            }
            result.push_str(m2);
            pos += 2;
            continue;
        }

        let s1 = c1.to_string();
        if let Some(m1) = h.get(s1.as_str()).copied() {
            if pending_sokuon {
                result.push_str(&m1[..1]);
                pending_sokuon = false;
            }
            result.push_str(m1);
            pos += 1;
            continue;
        }

        // 未知文字はそのまま残す
        result.push(c1);
        pos += 1;
        pending_sokuon = false;
    }

    if pending_sokuon {
        result.push('t');
    }

    result
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn へんかんがhenkanになる() {
        assert_eq!(kana_to_hepburn("へんかん"), "henkan");
    }

    #[test]
    fn しぜんげんごしょりがshizengengoshoriになる() {
        assert_eq!(kana_to_hepburn("しぜんげんごしょり"), "shizengengoshori");
    }

    #[test]
    fn にっきがnikkiになる_促音が次の子音を重ねる() {
        assert_eq!(kana_to_hepburn("にっき"), "nikki");
    }

    #[test]
    fn まっちゃがmatchaになる_促音とchの重複はtになる() {
        assert_eq!(kana_to_hepburn("まっちゃ"), "matcha");
    }

    #[test]
    fn かんじがkanjiになる() {
        assert_eq!(kana_to_hepburn("かんじ"), "kanji");
    }

    #[test]
    fn かんいとかにがどちらもkaniになる_d75の同音衝突素材() {
        assert_eq!(kana_to_hepburn("かんい"), "kani");
        assert_eq!(kana_to_hepburn("かに"), "kani");
    }

    #[test]
    fn 長音符がハイフンになる() {
        assert_eq!(kana_to_hepburn("ー"), "-");
    }
}
