//! 辞書変換CLIツール
//!
//! SKK-JISYO.LからSekka KVS形式（sled）への変換を行う。
//!
//! # 使い方
//! ```sh
//! sekka-dict-tool convert <入力ファイル> --output <出力パス>
//! ```
//!
//! # 注意
//! 現時点ではUTF-8エンコーディングのみ対応。
//! SKK-JISYO.Lは通常EUC-JPでエンコードされているため、
//! 事前に `nkf -w` 等でUTF-8に変換しておく必要がある。

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::Path;
use std::process;

/// 辞書エントリ
///
/// ライブラリ側の DictEntry と同一のフォーマット。
/// バイナリからライブラリクレートへの循環依存を避けるためローカルに定義する。
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
struct DictEntry {
    /// 変換結果の文字列
    word: String,
    /// 注釈（任意）
    annotation: Option<String>,
    /// 選択頻度（辞書変換時は常に0）
    frequency: u32,
}

/// 使い方を表示して終了する
fn print_usage() {
    eprintln!("使い方: sekka-dict-tool convert <入力ファイル> --output <出力パス>");
    eprintln!();
    eprintln!("サブコマンド:");
    eprintln!("  convert    SKK-JISYO形式からsled辞書データベースへ変換する");
    eprintln!();
    eprintln!("オプション:");
    eprintln!("  --output, -o <パス>    出力先のsledデータベースパス");
    eprintln!();
    eprintln!("注意: 入力ファイルはUTF-8エンコーディングである必要があります。");
    eprintln!("      EUC-JPの場合は事前に nkf -w 等で変換してください。");
}

/// SKK辞書の1行をパースして (読み, 候補リスト) を返す
///
/// # フォーマット
/// `読み /候補1/候補2;注釈/候補3/`
///
/// 候補に `;` が含まれる場合、`;` の前が変換結果、後が注釈となる。
fn parse_skk_line(line: &str) -> Option<(String, Vec<DictEntry>)> {
    // コメント行をスキップ
    if line.starts_with(";;") {
        return None;
    }

    // 空行をスキップ
    let line = line.trim();
    if line.is_empty() {
        return None;
    }

    // 読みと候補部分を分割する
    // フォーマット: "読み /候補1/候補2/"
    // 読みの後にスペースがあり、その後に "/" で始まる候補列が続く
    let space_pos = line.find(' ')?;
    let reading = &line[..space_pos];
    let candidates_part = line[space_pos..].trim();

    // 候補部分が "/" で始まっていなければ不正な行
    if !candidates_part.starts_with('/') {
        return None;
    }

    // "/" で分割して候補を取得する
    let entries: Vec<DictEntry> = candidates_part
        .split('/')
        .filter(|s| !s.is_empty())
        .map(|candidate| {
            // 候補に ";" が含まれる場合は注釈を分離する
            if let Some(semicolon_pos) = candidate.find(';') {
                let word = &candidate[..semicolon_pos];
                let annotation = &candidate[semicolon_pos + 1..];
                DictEntry {
                    word: word.to_string(),
                    annotation: if annotation.is_empty() {
                        None
                    } else {
                        Some(annotation.to_string())
                    },
                    frequency: 0,
                }
            } else {
                DictEntry {
                    word: candidate.to_string(),
                    annotation: None,
                    frequency: 0,
                }
            }
        })
        .collect();

    if entries.is_empty() {
        return None;
    }

    Some((reading.to_string(), entries))
}

/// SKK辞書ファイルを読み込み、sledデータベースに変換する
fn convert(input_path: &str, output_path: &str) -> Result<(), String> {
    let input = Path::new(input_path);
    if !input.exists() {
        return Err(format!("入力ファイルが見つかりません: {}", input_path));
    }

    // 出力先が既に存在する場合は警告して削除する
    let output = Path::new(output_path);
    if output.exists() {
        eprintln!("警告: 出力先 {} は既に存在します。上書きします。", output_path);
        if output.is_dir() {
            std::fs::remove_dir_all(output)
                .map_err(|e| format!("既存の出力先の削除に失敗しました: {}", e))?;
        } else {
            std::fs::remove_file(output)
                .map_err(|e| format!("既存の出力先の削除に失敗しました: {}", e))?;
        }
    }

    // 入力ファイルを開く
    let file = File::open(input)
        .map_err(|e| format!("入力ファイルを開けません: {}: {}", input_path, e))?;
    let reader = BufReader::new(file);

    // まず全行をパースしてメモリ上に蓄積する
    // 同じ読みが複数行に分かれている場合に対応するため
    let mut dict_map: HashMap<String, Vec<DictEntry>> = HashMap::new();
    let mut line_count: u64 = 0;
    let mut skip_count: u64 = 0;
    let mut error_count: u64 = 0;

    for (line_num, line_result) in reader.lines().enumerate() {
        let line = match line_result {
            Ok(l) => l,
            Err(e) => {
                eprintln!("警告: {}行目の読み込みに失敗しました: {}", line_num + 1, e);
                error_count += 1;
                continue;
            }
        };

        line_count += 1;

        // コメント行や空行はスキップ
        if line.starts_with(";;") || line.trim().is_empty() {
            skip_count += 1;
            continue;
        }

        match parse_skk_line(&line) {
            Some((reading, entries)) => {
                dict_map
                    .entry(reading)
                    .or_default()
                    .extend(entries);
            }
            None => {
                // パースに失敗した行（不正なフォーマット）
                eprintln!("警告: {}行目のパースに失敗しました: {}", line_num + 1, line);
                error_count += 1;
            }
        }
    }

    // sledデータベースを作成する
    let db = sled::open(output_path)
        .map_err(|e| format!("sledデータベースの作成に失敗しました: {}", e))?;

    let mut entry_count: u64 = 0;
    let mut candidate_count: u64 = 0;

    // 各読みに対してエントリをJSON形式でsledに書き込む
    for (reading, entries) in &dict_map {
        let json = serde_json::to_vec(entries)
            .map_err(|e| format!("JSONシリアライズに失敗しました (読み: {}): {}", reading, e))?;

        db.insert(reading.as_bytes(), json)
            .map_err(|e| format!("sledへの書き込みに失敗しました (読み: {}): {}", reading, e))?;

        entry_count += 1;
        candidate_count += entries.len() as u64;
    }

    // データベースをフラッシュして確実に永続化する
    db.flush()
        .map_err(|e| format!("sledデータベースのフラッシュに失敗しました: {}", e))?;

    // 統計情報を表示する
    println!("=== 変換完了 ===");
    println!("入力ファイル:   {}", input_path);
    println!("出力先:         {}", output_path);
    println!("総行数:         {}", line_count);
    println!("スキップ行数:   {}", skip_count);
    println!("エラー行数:     {}", error_count);
    println!("見出し語数:     {}", entry_count);
    println!("候補総数:       {}", candidate_count);

    Ok(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();

    // 引数が不足している場合は使い方を表示する
    if args.len() < 2 {
        print_usage();
        process::exit(1);
    }

    match args[1].as_str() {
        "convert" => {
            // "convert <入力ファイル> --output <出力パス>" の形式をパースする
            if args.len() < 3 {
                eprintln!("エラー: 入力ファイルが指定されていません。");
                print_usage();
                process::exit(1);
            }

            let input_file = &args[2];
            let mut output_path: Option<&str> = None;

            // --output / -o オプションを探す
            let mut i = 3;
            while i < args.len() {
                match args[i].as_str() {
                    "--output" | "-o" => {
                        if i + 1 >= args.len() {
                            eprintln!("エラー: --output オプションに値が指定されていません。");
                            process::exit(1);
                        }
                        output_path = Some(&args[i + 1]);
                        i += 2;
                    }
                    _ => {
                        eprintln!("エラー: 不明なオプション: {}", args[i]);
                        print_usage();
                        process::exit(1);
                    }
                }
            }

            let output_path = match output_path {
                Some(p) => p,
                None => {
                    eprintln!("エラー: --output オプションが指定されていません。");
                    print_usage();
                    process::exit(1);
                }
            };

            // 変換を実行する
            if let Err(e) = convert(input_file, output_path) {
                eprintln!("エラー: {}", e);
                process::exit(1);
            }
        }
        "--help" | "-h" | "help" => {
            print_usage();
        }
        other => {
            eprintln!("エラー: 不明なサブコマンド: {}", other);
            print_usage();
            process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_skk_line_basic() {
        // 基本的なエントリのパース
        let result = parse_skk_line("あい /愛/藍/");
        assert!(result.is_some());
        let (reading, entries) = result.unwrap();
        assert_eq!(reading, "あい");
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].word, "愛");
        assert_eq!(entries[0].annotation, None);
        assert_eq!(entries[0].frequency, 0);
        assert_eq!(entries[1].word, "藍");
    }

    #[test]
    fn test_parse_skk_line_with_annotation() {
        // 注釈付き候補のパース
        let result = parse_skk_line("きょう /今日;本日のこと/京/");
        assert!(result.is_some());
        let (reading, entries) = result.unwrap();
        assert_eq!(reading, "きょう");
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].word, "今日");
        assert_eq!(entries[0].annotation, Some("本日のこと".to_string()));
        assert_eq!(entries[1].word, "京");
        assert_eq!(entries[1].annotation, None);
    }

    #[test]
    fn test_parse_skk_line_comment() {
        // コメント行はNoneを返す
        let result = parse_skk_line(";; これはコメントです");
        assert!(result.is_none());
    }

    #[test]
    fn test_parse_skk_line_empty() {
        // 空行はNoneを返す
        assert!(parse_skk_line("").is_none());
        assert!(parse_skk_line("   ").is_none());
    }

    #[test]
    fn test_parse_skk_line_single_candidate() {
        // 候補が1つだけの場合
        let result = parse_skk_line("ひと /人/");
        assert!(result.is_some());
        let (reading, entries) = result.unwrap();
        assert_eq!(reading, "ひと");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].word, "人");
    }

    #[test]
    fn test_parse_skk_line_invalid_format() {
        // スペースがない不正な行
        assert!(parse_skk_line("不正な行").is_none());
    }

    #[test]
    fn test_parse_skk_line_no_slash() {
        // "/" で始まらない候補部分
        assert!(parse_skk_line("あ 不正").is_none());
    }

    #[test]
    fn test_dict_entry_serialization() {
        // DictEntryのJSON直列化を確認
        let entry = DictEntry {
            word: "東京".to_string(),
            annotation: Some("地名".to_string()),
            frequency: 0,
        };
        let json = serde_json::to_string(&entry).unwrap();
        let restored: DictEntry = serde_json::from_str(&json).unwrap();
        assert_eq!(entry, restored);
    }

    #[test]
    fn test_parse_skk_line_empty_annotation() {
        // セミコロンの後が空の場合、annotationはNoneになる
        let result = parse_skk_line("あ /亜;/");
        assert!(result.is_some());
        let (_, entries) = result.unwrap();
        assert_eq!(entries[0].word, "亜");
        assert_eq!(entries[0].annotation, None);
    }
}
