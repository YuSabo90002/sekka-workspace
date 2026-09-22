## Deferred Items

- `.planning/config.json` の `workflow.build_command` が `cmake --build` までしか実行せず、
  `cmake --install` を含まない。そのため `fcitx5-sekka/src/` を変更したあとに
  `build_command` をそのまま実行しても `.sekka-prefix/lib64/fcitx5/sekka.so`
  （fcitx5が実際にロードするインストール済み成果物）は更新されず、`e2e/conftest.py` の
  `sekka_addon_fresh` フィクスチャが提示する再ビルド手順を素直に実行しても stale の
  警告が消えない。02-03 実行時に実際に踏んだ（`libsekka/src/context.rs` を touch して
  再現・確認済み）。
  status: resolved
  **What:** `workflow.build_command` に `cmake --install fcitx5-sekka/build` を追記する必要が
  あった。あわせて `cmake -S ... -B ...` の設定行に `-DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"` を
  明示し、インストール先が `.sekka-prefix` であることをキャッシュ任せにしないようにした。
  **Found during:** 02-03 Task 1（`e2e/conftest.py` の `sekka_addon_fresh` フィクスチャ実装・検証中）
  **Resolved during:** 02-07 Task 1（orchestrator の assigned_handoff により、`.planning/config.json`
  は本プランの `files_modified` 外だが対応が指示された）。`fcitx5-sekka/src/sekka.cpp` を touch し、
  更新後の `workflow.build_command` を実行して `.sekka-prefix/lib64/fcitx5/sekka.so` の mtime が
  実際に更新されることを確認した（修正前: 1790090787 → 修正後: 1790094888）。
