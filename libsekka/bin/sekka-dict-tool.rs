//! 辞書変換CLIツール
//!
//! SKK-JISYO.Lから不変マスター辞書フォーマット（単一ファイル、mmap読み取り、
//! ローマ字索引同梱）への変換を行う。
//!
//! # 使い方
//! ```sh
//! sekka-dict-tool convert <入力ファイル> --output <出力パス> [--encoding <auto|utf-8|euc-jp>]
//! ```
//!
//! # 注意
//! 入力ファイルのエンコーディングは `--encoding` で指定する（既定 `auto`）。
//! `auto` はUTF-8として読めればそのまま使い、読めなければEUC-JPとして
//! デコードする。SKK-JISYO.Lは通常EUC-JPでエンコードされているため、
//! 外部コマンドによる手動のエンコーディング変換前処理は不要になった。
//! EUC-JPデコードで置換文字が出た場合（`had_errors`）はエラーとして
//! 非ゼロ終了する。

use sekka::dictionary::dict_format;
use sekka::dictionary::DictEntry;
use std::collections::BTreeMap;
use std::path::Path;
use std::process;

/// 使い方を表示して終了する
fn print_usage() {
    eprintln!(
        "使い方: sekka-dict-tool convert <入力ファイル> --output <出力パス> [--encoding <auto|utf-8|euc-jp>]"
    );
    eprintln!("      : sekka-dict-tool dump <ユーザー辞書パス>");
    eprintln!();
    eprintln!("サブコマンド:");
    eprintln!("  convert    SKK-JISYO形式から不変マスター辞書フォーマットへ変換する");
    eprintln!("  dump       ユーザー辞書の内容（読み・語・頻度）をタブ区切りで出力する");
    eprintln!();
    eprintln!("オプション:");
    eprintln!("  --output, -o <パス>    出力先の辞書ファイルパス");
    eprintln!("  --encoding <指定>      入力ファイルのエンコーディング（既定: auto）");
    eprintln!("                         auto:    UTF-8として読めなければEUC-JPとして読む");
    eprintln!("                         utf-8:   UTF-8として厳密に読む（失敗したらエラー）");
    eprintln!("                         euc-jp:  EUC-JPとして読む");
    eprintln!("  --force, -f            出力先が既存のディレクトリの場合、再帰削除して上書きする");
    eprintln!();
    eprintln!("dump の制約:");
    eprintln!(
        "  fcitx5が同じユーザー辞書を開いている間は実行できない（sledの単一プロセス排他ロック）。"
    );
    eprintln!("  出力にはユーザーが入力した語が平文で含まれるため、共有の場へ貼らないこと。");
}

/// 読み・語・頻度をタブ区切り3列の1行に整形する（D-101）
///
/// 注釈（`annotation`）は出さない。SC2が問うのは読み・語・頻度の3つであり、
/// 列を増やすとE2E側のパースが注釈の有無に依存してしまうため。
fn format_dump_line(reading: &str, entry: &DictEntry) -> String {
    format!("{}\t{}\t{}", reading, entry.word, entry.frequency)
}

/// ユーザー辞書を読み取り専用で開き、全エントリをタブ区切り3列で標準出力へ出す
/// （D-101）
///
/// `UserDict::open`と`Dictionary::prefix_search`以外のAPIを呼ばない
/// （T-04-03-02: dumpはユーザー辞書を書き換えてはならない）。
///
/// `UserDict::open`が失敗した場合は、sledの単一プロセス排他ロック
/// （`fs2::FileExt::try_lock_exclusive`、非ブロッキング）にfcitx5が同じ
/// ユーザー辞書を開いている間は原理的に引っかかるため、`DictError`の
/// `Display`に加えてfcitx5使用中の可能性を示す補足メッセージを出して
/// その場で終了する（呼び出し元でのエラーハンドリングを重ねない）。
/// `prefix_search`が失敗した場合は`DictError`をそのまま呼び出し元へ返す
/// （補足メッセージは付けない。ロック競合以外の原因のため）。
fn dump(path: &str) -> Result<(), sekka::dictionary::DictError> {
    let dict = match sekka::dictionary::user_dict::UserDict::open(path) {
        Ok(dict) => dict,
        Err(e) => {
            eprintln!("エラー: ユーザー辞書を開けません: {}", e);
            eprintln!(
                "（fcitx5がこのファイルを使用中の可能性があります。終了後に再試行してください）"
            );
            process::exit(1);
        }
    };

    let results = sekka::dictionary::Dictionary::prefix_search(&dict, "")?;
    for (reading, entries) in results {
        for entry in entries {
            println!("{}", format_dump_line(&reading, &entry));
        }
    }

    Ok(())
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

/// 入力バイト列を `encoding` の指定に従ってテキストへデコードする。
///
/// - `"utf-8"`: 厳密なUTF-8デコード。失敗したらエラー。
/// - `"euc-jp"`: `encoding_rs::EUC_JP` でデコード。`had_errors` が真なら
///   置換文字が混じったということなのでエラー（02.1-RESEARCH.md Pitfall 4）。
/// - `"auto"`: まずUTF-8として試し、成功すればそのまま使う。失敗したら
///   EUC-JPとしてデコードする（`had_errors` が真ならエラー）。
/// - それ以外の文字列: 不明なエンコーディング指定としてエラー。
fn decode_input(bytes: &[u8], encoding: &str) -> Result<String, String> {
    match encoding {
        "utf-8" => std::str::from_utf8(bytes)
            .map(|s| s.to_string())
            .map_err(|e| format!("入力ファイルがUTF-8として不正です: {}", e)),
        "euc-jp" => {
            let (text, _, had_errors) = encoding_rs::EUC_JP.decode(bytes);
            if had_errors {
                Err(
                    "入力ファイルをEUC-JPとしてデコードできませんでした（不正なバイト列が含まれています）"
                        .to_string(),
                )
            } else {
                Ok(text.into_owned())
            }
        }
        "auto" => {
            if let Ok(s) = std::str::from_utf8(bytes) {
                Ok(s.to_string())
            } else {
                let (text, _, had_errors) = encoding_rs::EUC_JP.decode(bytes);
                if had_errors {
                    Err("入力ファイルはUTF-8でもEUC-JPでもないバイト列です".to_string())
                } else {
                    Ok(text.into_owned())
                }
            }
        }
        other => Err(format!(
            "不明なエンコーディング指定です: {} (auto/utf-8/euc-jp のいずれかを指定してください)",
            other
        )),
    }
}

/// SKK辞書ファイルを読み込み、不変マスター辞書フォーマットへ変換する
///
/// `force` が偽で出力先が既存の**ディレクトリ**（旧sled形式など）の場合はエラーで
/// 中断する（02.1-REVIEW WR-05: `-o`/`--output` の指定ミスでホームディレクトリや
/// 既存のユーザー辞書ディレクトリを無警告同然（ビルドログに紛れやすい1行警告の
/// み）で再帰削除してしまう事故を防ぐ）。単一ファイルの上書きは通常のCLI挙動
/// として引き続き `--force` なしで許可する。
fn convert(input_path: &str, output_path: &str, encoding: &str, force: bool) -> Result<(), String> {
    let input = Path::new(input_path);
    if !input.exists() {
        return Err(format!("入力ファイルが見つかりません: {}", input_path));
    }

    // 出力先が既に存在する場合は警告して削除する。ファイル（不変フォーマット）・
    // ディレクトリ（旧sled形式）のどちらでも上書きできるように両対応を残すが、
    // ディレクトリの再帰削除だけは明示的な --force を要求する。
    let output = Path::new(output_path);
    if output.exists() {
        if output.is_dir() {
            if !force {
                return Err(format!(
                    "出力先 {} は既存のディレクトリです。誤って重要なディレクトリを\
                     再帰削除する事故を防ぐため、削除して上書きするには --force/-f を\
                     明示的に指定してください。",
                    output_path
                ));
            }
            eprintln!(
                "警告: 出力先 {} は既存のディレクトリです。--force が指定されたため再帰削除して上書きします。",
                output_path
            );
            std::fs::remove_dir_all(output)
                .map_err(|e| format!("既存の出力先の削除に失敗しました: {}", e))?;
        } else {
            eprintln!(
                "警告: 出力先 {} は既に存在します。上書きします。",
                output_path
            );
            std::fs::remove_file(output)
                .map_err(|e| format!("既存の出力先の削除に失敗しました: {}", e))?;
        }
    }

    // 入力ファイルをバイト列として読み、指定されたエンコーディングでテキストへ落とす
    let bytes = std::fs::read(input)
        .map_err(|e| format!("入力ファイルを開けません: {}: {}", input_path, e))?;
    let text = decode_input(&bytes, encoding)?;

    // まず全行をパースしてメモリ上に蓄積する。BTreeMapはwrite_dictが要求する
    // キー順ソート済み中間表現をそのまま兼ねる（同じ読みが複数行に分かれている
    // 場合への対応も兼ねる）
    let mut dict_map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
    let mut line_count: u64 = 0;
    // デコードはすでに完了しているため、行読み込み自体のI/Oエラーは起きない。
    // error_countは「パースに失敗した行」だけを数える。
    let mut skip_count: u64 = 0;
    let mut error_count: u64 = 0;

    for (line_num, line) in text.lines().enumerate() {
        line_count += 1;

        // コメント行や空行はスキップ
        if line.starts_with(";;") || line.trim().is_empty() {
            skip_count += 1;
            continue;
        }

        match parse_skk_line(line) {
            Some((reading, entries)) => {
                dict_map.entry(reading).or_default().extend(entries);
            }
            None => {
                // パースに失敗した行（不正なフォーマット）
                eprintln!("警告: {}行目のパースに失敗しました: {}", line_num + 1, line);
                error_count += 1;
            }
        }
    }

    let entry_count = dict_map.len() as u64;
    let candidate_count: u64 = dict_map.values().map(|entries| entries.len() as u64).sum();

    // 不変マスター辞書フォーマットで書き出す。ヘッダ・オフセット表・ローマ字索引
    // の構築はすべてwrite_dictの責務であり、ここでフォーマットを再実装しない。
    dict_format::write_dict(output, &dict_map)
        .map_err(|e| format!("辞書ファイルの書き出しに失敗しました: {}", e))?;

    // 生成した辞書を読み取り専用（0444）にする。マスター辞書はfcitx5側でmmapされ、
    // マップ中に書き換えられるとSIGBUSでプロセスごと落ちるため、02.1-REVIEW CR-01の
    // 修正で `openDictionaries` は「実行ユーザーが書き込めるパス」のロードを拒否する。
    // その不変条件を満たす責務は、辞書を生成したこのツール自身が負う——生成物が
    // 0644のままだと、自分で変換して ~/.local/share などに置いたユーザーの辞書が
    // ロード拒否され、変換が黙ってひらがなのままになる。
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        std::fs::set_permissions(output, std::fs::Permissions::from_mode(0o444)).map_err(|e| {
            format!(
                "生成した辞書ファイルを読み取り専用にできませんでした: {}",
                e
            )
        })?;
    }

    // write_dictは索引件数を返さないため、書き出したファイルを開き直して
    // ヘッダのroman_countとファイルサイズを読む（02.1-03-PLAN.md action item 2）。
    let written_bytes = std::fs::read(output)
        .map_err(|e| format!("生成した辞書ファイルの読み込みに失敗しました: {}", e))?;
    let file_size = written_bytes.len() as u64;
    let roman_count = dict_format::DictView::new(&written_bytes).roman_count() as u64;

    // 統計情報を表示する
    println!("=== 変換完了 ===");
    println!("入力ファイル:         {}", input_path);
    println!("出力先:               {}", output_path);
    println!("総行数:               {}", line_count);
    println!("スキップ行数:         {}", skip_count);
    println!("エラー行数:           {}", error_count);
    println!("見出し語数:           {}", entry_count);
    println!("候補総数:             {}", candidate_count);
    println!("辞書ファイルサイズ:   {} バイト", file_size);
    println!("ローマ字索引件数:     {}", roman_count);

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
            // "convert <入力ファイル> --output <出力パス> [--encoding <指定>]" の形式をパースする
            if args.len() < 3 {
                eprintln!("エラー: 入力ファイルが指定されていません。");
                print_usage();
                process::exit(1);
            }

            let input_file = &args[2];
            let mut output_path: Option<&str> = None;
            let mut encoding: &str = "auto";
            let mut force = false;

            // --output / -o / --encoding / --force / -f オプションを探す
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
                    "--encoding" => {
                        if i + 1 >= args.len() {
                            eprintln!("エラー: --encoding オプションに値が指定されていません。");
                            process::exit(1);
                        }
                        let value = args[i + 1].as_str();
                        if !matches!(value, "auto" | "utf-8" | "euc-jp") {
                            eprintln!(
                                "エラー: --encoding には auto/utf-8/euc-jp のいずれかを指定してください: {}",
                                value
                            );
                            process::exit(1);
                        }
                        encoding = value;
                        i += 2;
                    }
                    "--force" | "-f" => {
                        force = true;
                        i += 1;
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
            if let Err(e) = convert(input_file, output_path, encoding, force) {
                eprintln!("エラー: {}", e);
                process::exit(1);
            }
        }
        "dump" => {
            // "dump <ユーザー辞書パス>" の形式をパースする
            if args.len() < 3 {
                eprintln!("エラー: ユーザー辞書のパスが指定されていません。");
                print_usage();
                process::exit(1);
            }

            // dump自体がUserDict::openの失敗時に直接process::exitするため、
            // ここで返ってくるErrはprefix_searchの失敗のみ
            if let Err(e) = dump(&args[2]) {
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

    /// EUC-JPフィクスチャを自動判別で読み、にほんごの候補に日本語が入ることを確認する。
    #[test]
    fn eucjpフィクスチャを自動判別で読める() {
        let bytes = std::fs::read(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../e2e/fixtures/mini-dict-eucjp.skk"
        ))
        .expect("EUC-JPフィクスチャの読み込みに失敗");
        let text = decode_input(&bytes, "auto").expect("自動判別デコードに失敗");

        let mut found_nihongo = false;
        for line in text.lines() {
            if let Some((reading, entries)) = parse_skk_line(line) {
                if reading == "にほんご" {
                    found_nihongo = entries.iter().any(|e| e.word == "日本語");
                }
            }
        }
        assert!(found_nihongo, "にほんごの候補に日本語が入っていない");
    }

    /// UTF-8のミニ辞書を自動判別で読んでも壊れないことを確認する。
    #[test]
    fn utf8ミニ辞書を自動判別で読んでも壊れない() {
        let bytes = std::fs::read(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../e2e/fixtures/mini-dict.skk"
        ))
        .expect("UTF-8ミニ辞書の読み込みに失敗");
        let text = decode_input(&bytes, "auto").expect("自動判別デコードに失敗");

        let mut found_nihongo = false;
        for line in text.lines() {
            if let Some((reading, entries)) = parse_skk_line(line) {
                if reading == "にほんご" {
                    found_nihongo = entries.iter().any(|e| e.word == "日本語");
                }
            }
        }
        assert!(found_nihongo, "にほんごの候補に日本語が入っていない");
    }

    /// UTF-8でもEUC-JPでもないバイト列はエラーになることを確認する。
    #[test]
    fn utf8でもeucjpでもないバイト列はエラーになる() {
        let bytes: &[u8] = &[0xFF, 0xFE, 0x00];
        let result = decode_input(bytes, "auto");
        assert!(
            result.is_err(),
            "不正なバイト列がデコードに成功してしまった"
        );
    }

    /// convertがSKKソースから不変フォーマットの単一ファイルを生成し、
    /// ImmutableFileDictで開き直すと元の読み・候補・並びが戻ること（主verify）。
    /// D-74の前提（送りあり慣習キーは索引に入らない）とD-75（同音ローマ字の
    /// 衝突は全部拾う）も合わせて確認する。
    #[test]
    fn convertが不変フォーマットの単一ファイルを生成し往復できる() {
        use sekka::dictionary::immutable_dict::ImmutableFileDict;
        use sekka::dictionary::Dictionary;

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let input_path = tmp.path().join("input.skk");
        std::fs::write(
            &input_path,
            "にほんご /日本語/\nかんじ /漢字/幹事/\nかんい /簡易/\nかに /蟹/\nかんj /感/\nおこなu /行/\n",
        )
        .expect("入力ファイルの書き込みに失敗");
        let output_path = tmp.path().join("output.dict");

        convert(
            input_path.to_str().unwrap(),
            output_path.to_str().unwrap(),
            "auto",
            false,
        )
        .expect("convertに失敗");

        assert!(
            output_path.is_file(),
            "生成物はディレクトリではなく単一ファイルのはず"
        );

        let dict = ImmutableFileDict::open(&output_path).expect("辞書のオープンに失敗");

        let nihongo = dict.lookup("にほんご").expect("lookupに失敗");
        assert!(nihongo.iter().any(|e| e.word == "日本語"));

        // SKKソースの並びが保たれる(漢字→幹事の順)
        let kanji = dict.lookup("かんじ").expect("lookupに失敗");
        assert_eq!(kanji.len(), 2);
        assert_eq!(kanji[0].word, "漢字");
        assert_eq!(kanji[1].word, "幹事");

        // D-75: かんい/かに はどちらも正準ローマ字kaniで両方拾える
        let bucket_ka = dict.roman_bucket("ka").expect("roman_bucketに失敗");
        let ka_readings: Vec<&str> = bucket_ka.iter().map(|rk| rk.reading.as_str()).collect();
        assert!(ka_readings.contains(&"かんい"), "{:?}", ka_readings);
        assert!(ka_readings.contains(&"かに"), "{:?}", ka_readings);
        // D-74の前提: 送りあり慣習キー(かんj)は索引に入らない
        assert!(!ka_readings.contains(&"かんj"), "{:?}", ka_readings);

        let bucket_ok = dict.roman_bucket("ok").expect("roman_bucketに失敗");
        let ok_readings: Vec<&str> = bucket_ok.iter().map(|rk| rk.reading.as_str()).collect();
        assert!(!ok_readings.contains(&"おこなu"), "{:?}", ok_readings);
    }

    /// 02.1-REVIEW WR-05: 出力先が既存のディレクトリの場合、`force: false`では
    /// 削除されずにエラーになり、ディレクトリとその中身が無傷で残ることを確認する。
    #[test]
    fn 出力先が既存ディレクトリだとforce無しではエラーで中身が消えない() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let input_path = tmp.path().join("input.skk");
        std::fs::write(&input_path, "にほんご /日本語/\n").expect("入力ファイルの書き込みに失敗");

        let output_dir = tmp.path().join("existing-dir");
        std::fs::create_dir(&output_dir).expect("既存ディレクトリの作成に失敗");
        let sentinel = output_dir.join("do-not-delete.txt");
        std::fs::write(&sentinel, "大事なファイル").expect("番人ファイルの書き込みに失敗");

        let result = convert(
            input_path.to_str().unwrap(),
            output_dir.to_str().unwrap(),
            "auto",
            false,
        );

        assert!(
            result.is_err(),
            "既存ディレクトリへのforce無し変換は失敗するはず"
        );
        assert!(
            output_dir.is_dir(),
            "force無しでは既存ディレクトリは削除されないはず"
        );
        assert!(
            sentinel.exists(),
            "force無しでは既存ディレクトリの中身は無傷のはず"
        );
    }

    /// 同じ状況で `force: true` を渡すと既存ディレクトリが削除され、
    /// 変換が成功することを確認する。
    #[test]
    fn 出力先が既存ディレクトリでもforce指定なら削除して変換できる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let input_path = tmp.path().join("input.skk");
        std::fs::write(&input_path, "にほんご /日本語/\n").expect("入力ファイルの書き込みに失敗");

        let output_dir = tmp.path().join("existing-dir");
        std::fs::create_dir(&output_dir).expect("既存ディレクトリの作成に失敗");
        std::fs::write(output_dir.join("stale.txt"), "古いファイル")
            .expect("番人ファイルの書き込みに失敗");

        convert(
            input_path.to_str().unwrap(),
            output_dir.to_str().unwrap(),
            "auto",
            true,
        )
        .expect("force指定時のconvertは成功するはず");

        assert!(
            output_dir.is_file(),
            "force指定時は既存ディレクトリが削除され、単一ファイルに置き換わるはず"
        );
    }

    /// EUC-JPフィクスチャからconvertした生成物で、にほんごが引けることを確認する
    /// （EUC-JP→UTF-8→パース→不変フォーマット書き出し→mmap読み出しの通し）。
    #[test]
    fn eucjpフィクスチャからconvertした辞書でにほんごが引ける() {
        use sekka::dictionary::immutable_dict::ImmutableFileDict;
        use sekka::dictionary::Dictionary;

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let output_path = tmp.path().join("eucjp-output.dict");
        let input_path = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../e2e/fixtures/mini-dict-eucjp.skk"
        );

        convert(input_path, output_path.to_str().unwrap(), "auto", false).expect("convertに失敗");

        let dict = ImmutableFileDict::open(&output_path).expect("辞書のオープンに失敗");
        let nihongo = dict.lookup("にほんご").expect("lookupに失敗");
        assert!(nihongo.iter().any(|e| e.word == "日本語"));
    }

    /// 生成した辞書が読み取り専用（0444）で、実行ユーザーから書き込めないことを
    /// 確認する。fcitx5側の `openDictionaries` は書き込み可能なパスをロード拒否する
    /// （02.1-REVIEW CR-01）ため、0644のまま生成すると生成物がそのままでは使えない。
    #[cfg(unix)]
    #[test]
    fn convertの生成物は読み取り専用になる() {
        use std::os::unix::fs::PermissionsExt;

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let output_path = tmp.path().join("readonly-output.dict");
        let input_path = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../e2e/fixtures/mini-dict-eucjp.skk"
        );

        convert(input_path, output_path.to_str().unwrap(), "auto", false).expect("convertに失敗");

        let mode = std::fs::metadata(&output_path)
            .expect("生成物のmetadata取得に失敗")
            .permissions()
            .mode()
            & 0o777;
        assert_eq!(
            mode, 0o444,
            "生成した辞書は0444であるべき（実測: {:o}）",
            mode
        );

        // 実行ユーザーから書き込めないこと自体を、開けるかどうかで直接確かめる。
        assert!(
            std::fs::OpenOptions::new()
                .write(true)
                .open(&output_path)
                .is_err(),
            "生成した辞書が実行ユーザーから書き込めてはいけない（fcitx5がロードを拒否する）"
        );
    }

    /// `dump` サブコマンドの出力整形（D-101）: 読み・語・頻度をタブ区切り3列で
    /// 並べる。期待値を逐語で固定する。
    #[test]
    fn format_dump_lineは読みと語と頻度をタブ区切りで並べる() {
        let entry = DictEntry::new("幹事").with_frequency(3);
        let line = format_dump_line("かんじ", &entry);
        assert_eq!(line, "かんじ\t幹事\t3");
    }

    /// `dump` はユーザー辞書を書き換えずに全エントリを走査できることを確認する
    /// （D-101 / T-04-03-02）。呼び出し前後で `prefix_search("")` の結果が
    /// 一致することを直接確かめる。
    #[test]
    fn dumpは書き込みをせずに全エントリを走査できる() {
        use sekka::dictionary::user_dict::UserDict;
        use sekka::dictionary::Dictionary;

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let db_path = tmp.path().join("user-dict.db");

        {
            let dict = UserDict::open(&db_path).expect("ユーザー辞書のオープンに失敗");
            dict.record_selection("かんじ", "幹事")
                .expect("record_selectionに失敗");
            dict.record_selection("かんじ", "漢字")
                .expect("record_selectionに失敗");
            dict.record_selection("かんj", "感")
                .expect("record_selectionに失敗");
            dict.save().expect("saveに失敗");
        }

        let before = {
            let dict = UserDict::open(&db_path).expect("ユーザー辞書の再オープンに失敗");
            Dictionary::prefix_search(&dict, "").expect("prefix_searchに失敗")
        };

        let result = dump(db_path.to_str().unwrap());
        assert!(result.is_ok(), "dumpはOk(())を返すはず: {:?}", result);

        let after = {
            let dict = UserDict::open(&db_path).expect("ユーザー辞書の再々オープンに失敗");
            Dictionary::prefix_search(&dict, "").expect("prefix_searchに失敗")
        };

        assert_eq!(before, after, "dumpの前後でエントリが変化してはいけない");
    }
}
