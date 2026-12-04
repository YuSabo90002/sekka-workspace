# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版 — libsekka だけ 0.12.1。`libsekka/Cargo.toml:3` と `libsekka/Cargo.lock:666-667`（`name = "sekka"` の次の行）の2行。SONAME は cargo-c の 0.x の規則で major.minor の `libsekka.so.0.12` のまま（INTENT SC1・E1・E2、「1. (a)」2026-12-05）
- fcitx5-sekka は変えない — `check_libsekka_tag.sh` は fcitx5-sekka の版と `flake.nix`・`flake.lock` の libsekka のタグの一致を求め、`flake.lock` は公開済みのタグでしか作れない。fcitx5-sekka の 0.12.1 は libsekka `v0.12.1` の公開の後の M020（INTENT SC2・E3・E4・N2・Scope: out）
- 修正の中身 — ロック待ち（`LOCK_WAIT_LIMIT`、`libsekka/src/dictionary/user_dict.rs:157`）は M018 で入っており、`libsekka/src/` は変えない（INTENT SC4、evidence-codebase.md）
- merge の手順 — `PUBLISHING.md` の「### 公開の順序とタグ」より前に PR の取り込みの節を足す。checks の完了・成功を待つ、checks が無いときも待つ、merge commit か rebase merge、例外は PR に文書化された承認だけ、`master` は保護されておらず強制できない（INTENT SC3・E5・E6・N3、DOCS-AUDIT #41 fix-doc、「2. (a)」2026-12-05）
- 公開 — ship と merge の後の手作業。milestone の中で公開リポジトリへ push・タグを付けない（INTENT N1・Scope: out）
- 検証の安全・言語・project Verify — M018 と同じ（INTENT Constraints・N4）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの独立した task。T001 が libsekka の版（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`）、T002 が `PUBLISHING.md` の PR の取り込みの節。ファイルは重ならない。
- **Pitfalls → tasks**: `cargo build --offline` が lock を書き換えるときも `sekka` の1行以外を残さない → T001。`readelf` はロケールで訳語を出す → `LC_ALL=C`（T001）。スクリプトはガードの都合で `./bin/...` で呼ぶ（T001）。`PUBLISHING.md` のほかの行を書き換えない → T002。

## User rulings

- 「1. (a) 2. (a)」（2026-12-04、M019 の目的と DOCS-AUDIT #41）
- 「1. (a) 2. (a)」（2026-12-05、範囲と merge の手順の場所）
- 「1. (a) 2. (a)」（2026-12-05、alignment queue: #41 をこの plan に入れる、#31〜#36・#40 は M018 の task 番号で記入）
