## Deferred Items

- `.planning/config.json` の `workflow.build_command` が `cmake --build` までしか実行せず、
  `cmake --install` を含まない。そのため `fcitx5-sekka/src/` を変更したあとに
  `build_command` をそのまま実行しても `.sekka-prefix/lib64/fcitx5/sekka.so`
  （fcitx5が実際にロードするインストール済み成果物）は更新されず、`e2e/conftest.py` の
  `sekka_addon_fresh` フィクスチャが提示する再ビルド手順を素直に実行しても stale の
  警告が消えない。02-03 実行時に実際に踏んだ（`libsekka/src/context.rs` を touch して
  再現・確認済み）。
  status: open
  **What:** `workflow.build_command` に `cmake --install fcitx5-sekka/build` （または
  `cmake --build fcitx5-sekka/build --target install`）を追記する必要がある。
  **Found during:** 02-03 Task 1（`e2e/conftest.py` の `sekka_addon_fresh` フィクスチャ実装・検証中）
  **Scope:** `.planning/config.json` は本プランの `files_modified` に含まれておらず、
  かつこの不備は本プランが作った変更が原因ではない（pre-existing）ため、本プランでは
  修正しない。次に `fcitx5-sekka/src/` を変更するプラン、または `.planning/config.json` を
  扱うプランで対応すること。
