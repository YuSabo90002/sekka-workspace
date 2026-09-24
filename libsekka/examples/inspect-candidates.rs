//! 候補列の全件を層・スコア・頻度つきで実測するための再実行可能な測定ツール
//!
//! (a) このツールは D-89②（候補列が変化したとき、変化した候補を1件ずつ理由つきで
//!     記録する）と D-89③（第1候補が1つでも変わったら実行を止めて人間に相談する）の
//!     運用のために存在する。E2E の候補ウィンドウは1ページぶんしか届かず、
//!     SymSpell 層で数百件に伸びた候補列の差分を確認できないため、候補列の全件を
//!     順序どおり見られる手段が必要になった。
//!
//! (b) Phase 3 の `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md` §Ⅰ の
//!     ベースライン表を作った測定（`cargo run --example inspect-dict`）は使い捨てで
//!     git 管理下に残っておらず、`libsekka/src/capi.rs` のコメントがその名前を参照した
//!     まま宙に浮いていた。今回は役割が違う（辞書キーの生データではなく候補列そのもの）
//!     ため別名 `inspect-candidates` として置き直し、同じ数字を再現できる形にした。
//!     `capi.rs` のコメントには触れていない。
//!
//! (c) このツールが `SekkaContext` に載せるのはマスター辞書1本だけである。ユーザーの
//!     学習履歴を持つ辞書は一切開かない。標準出力に出るのは、与えられたマスター辞書と
//!     ローマ字入力から機械的に導かれる候補列だけである。
//!
//! # 使い方
//! ```sh
//! cargo run --release --example inspect-candidates -- <辞書パス> <ローマ字入力>...
//! ```
//!
//! 候補生成のロジックはここに一切持たない。`SekkaContext` と `ImmutableFileDict` を
//! 本番と同じ経路（1文字ずつ `process_key` → Ctrl-J で確定表示 → もう一度 Ctrl-J で
//! 選び直し → `get_candidates()`）で組み立てるだけである。

use std::process;
use std::sync::Arc;

use sekka::context::SekkaContext;
use sekka::dictionary::immutable_dict::ImmutableFileDict;
use sekka::dictionary::Dictionary;

fn print_usage() {
    eprintln!("使い方: inspect-candidates <辞書パス> <ローマ字入力>...");
    eprintln!();
    eprintln!("マスター辞書1本を読み込み、指定したローマ字入力それぞれについて");
    eprintln!("確定表示（第1候補）と候補列の全件を層・スコア・頻度つきで出力する。");
}

/// ローマ字入力→Ctrl-J（プリエディットに確定表示を配置）→Ctrl-J（選び直しへ）を行い、
/// (確定表示の文字列, 候補列の全件) を返す。
///
/// `libsekka/src/context.rs` のテストヘルパー `確定して選び直す` と同じ打鍵の
/// 流れを踏む（本番と別経路で測らないため、ここでロジックを再実装しない）。
fn 確定して候補列を取り出す(
    ctx: &mut SekkaContext,
    input: &str,
) -> Result<(String, Vec<sekka::candidate::Candidate>), String> {
    for ch in input.chars() {
        ctx.process_key(ch, false);
    }
    let staged = ctx.process_key('\0', true);
    if !staged {
        return Err(format!(
            "入力 {} でCtrl-Jが第1候補をプリエディットに置きませんでした",
            input
        ));
    }
    let committed = ctx.get_preedit().to_string();
    let entered = ctx.process_key('\0', true);
    if !entered {
        return Err(format!(
            "入力 {} で確定表示状態からの再Ctrl-Jが選び直しに入りませんでした",
            input
        ));
    }
    let candidates = ctx.get_candidates().to_vec();
    Ok((committed, candidates))
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        print_usage();
        process::exit(1);
    }

    let dict_path = &args[1];
    let inputs = &args[2..];

    let dict = match ImmutableFileDict::open(dict_path) {
        Ok(d) => d,
        Err(e) => {
            eprintln!("辞書ファイルを開けません: {}: {}", dict_path, e);
            process::exit(1);
        }
    };
    let dict: Arc<dyn Dictionary> = Arc::new(dict);

    for input in inputs {
        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::clone(&dict)]);

        match 確定して候補列を取り出す(&mut ctx, input) {
            Ok((committed, candidates)) => {
                println!("=== 入力: {} ===", input);
                println!("確定表示: {}", committed);
                println!("候補数: {}", candidates.len());
                for (rank, candidate) in candidates.iter().enumerate() {
                    println!(
                        "{}\t{}\t{}\t{}\t{}",
                        rank,
                        candidate.tier,
                        candidate.score,
                        candidate.frequency,
                        candidate.display
                    );
                }
            }
            Err(e) => {
                eprintln!("入力 {} の測定に失敗しました: {}", input, e);
                process::exit(1);
            }
        }
    }
}
