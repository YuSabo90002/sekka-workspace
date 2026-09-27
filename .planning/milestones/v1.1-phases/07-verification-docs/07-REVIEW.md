---
phase: 07-verification-docs
reviewed: 2026-09-27T00:00:00Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - e2e/conftest.py
  - e2e/test_dictionary_search.py
  - e2e/test_launcher_env_overrides.py
  - e2e/test_user_dict_default_path.py
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/README.md
  - libsekka/README.en.md
  - libsekka/README.md
  - specs/001-fcitx5-sekka-impl/quickstart.md
  - specs/001-fcitx5-sekka-impl/research.md
  - specs/001-fcitx5-sekka-impl/spec.md
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-09-27T00:00:00Z
**Depth:** standard
**Files Reviewed:** 11
**Status:** issues_found

## Summary

`e2e/conftest.py` の Phase 7 差分（`OMIT_LINE` センチネル、`env_overrides` の許可リスト方式、`package_prefix` / `convert_skk_dictionary` の新設）と、それを使う `test_dictionary_search.py` / `test_launcher_env_overrides.py` / `test_user_dict_default_path.py`、および対応する README・spec 更新を読んだ。

最重要の観点だった (1) 空アサーションでの vacuous pass、(2) `env_overrides` による隔離破りは、いずれも実害のある欠陥は見つからなかった。具体的には:

- `env_overrides` の許可リスト検査（`_OVERRIDABLE_ENV_VARS = ("XDG_DATA_DIRS", "XDG_DATA_HOME")`）はファイル書き込み・プロセス起動より前に必ず通り、その直後に `assert_isolation_invariants(env)` が上書き後の環境そのものを検査する構造になっている。`test_launcher_env_overrides.py` はこの門番を実際に踏んで `AssertionError` が上がることまで確認しており、狙いどおりに機能している。
- `test_dictionary_search.py` の主要テストは `/proc/<pid>/environ` を読んで実際に起動したプロセスの環境変数を検証してから、辞書のロード有無をログ行と実際の変換結果の両方で確認しており、「渡した値と実際にプロセスへ渡った値が違う」「アサーションが空で発火しない」という vacuous pass のパターンには当てはまらない。
- README（日英）・quickstart.md・research.md・spec.md の探索順序・0444必須・書き込み拒否・v1.0旧既定値の読み替え・書き戻ししない、といった記述は `fcitx5-sekka/src/sekkadictpath.{h,cpp}` / `sekkaconfig.h` / `sekka.cpp` の実装と突き合わせて確認し、一致していた。

一方で、ドキュメントの記述が実装の挙動を部分的にしか説明していない箇所と、`_write_sekka_conf` の型拡張に伴う隔離安全性のガードの抜けを見つけた。詳細は以下を参照。

## Warnings

### WR-01: README「辞書の探索」が成功時にも個別の「見つからない」通知/ログが出ることを説明していない

**File:** `fcitx5-sekka/README.md:79-101`, `fcitx5-sekka/README.en.md:83-110`

**Issue:** README は「どこにも見つからないときは、探した場所を並べた通知が出る」「書き込み可能・壊れている・読めない辞書は、理由を通知したうえで飛ばし、次の候補を試す」の2つしか述べておらず、読者は「通知は失敗時（全滅時）か、書き込み可能／壊れている／読めない、の3種別だけ」という理解をする。

しかし実装（`fcitx5-sekka/src/sekkadictpath.cpp` の `buildMasterDictionaryNotices`、`fcitx5-sekka/src/sekka.cpp:492-546`）では、探索が**最終的に成功した場合でも**、途中でスキップされた各候補（`DictCandidateOutcome::NotFound` を含む）について個別の通知・`FCITX_WARN` ログが無条件に生成される。`buildMasterDictionaryNotices` は `walk.attempts` を全走査し、`Loaded` 以外は種別を問わず1件ずつ notice を積む。「集約サマリ（見つからない場所の一覧）」だけが `resolved.isSearch && !walk.adopted` の場合に限定されている。

具体的には、この Phase 7 で追加された `test_dictionary_search.py::test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる` はまさにこのパターンを踏む — 候補1（`$XDG_DATA_HOME/fcitx5`）は存在せず `NotFound`、候補2（prefix）で `Loaded` となる。このテストは `enable_addons` にデフォルト値（`notifications` 抜き）を使っているため DBus 通知は observable ではないが、`FCITX_WARN() << "master dictionary not found: $XDG_DATA_HOME/fcitx5/sekka/master-dict.db"` 相当のログは出ているはずであり、テストはそれを確認も否定もしていない。

実運用上は「ユーザー辞書を自分で置いていない（＝ごく普通の状態）」だけで、探索が成功しているにもかかわらず `notifications` アドオン経由で「辞書が見つかりません」に読めるポップアップが毎起動出る可能性がある。README はこの挙動を一切開示していないため、ユーザー・開発者ともに「壊れている」と誤解しうる。

**Fix:** README の「辞書の探索」節に、「探索の途中で単に存在しない候補にも個別に通知/ログが出る（探索全体が最終的に成功したかどうかに関係なく）」ことを明記する。あるいは、これが望ましくない挙動なのであれば（多くの場合はそう見える）、`buildMasterDictionaryNotices` 側で `NotFound` を「探索モードかつ最終的に不採用だったときだけ通知する」ように直すことを検討し、本 REVIEW を書き戻し対象の gap として扱う。

```md
- 探索の各候補のうち、単に存在しないだけの場所についても、最終的に別の候補で
  辞書が読み込めた場合を含めて、通知/ログが個別に出る（書き込み可能・壊れて
  いる・読めない場合と同様）。ユーザー辞書を自分で用意していない場合、
  `$XDG_DATA_HOME/fcitx5/` に辞書が無いという通知が毎回出ることがある。
```

### WR-02: `_write_sekka_conf` が `str` の `user_dict_db` を無検証で `mkdir(parents=True)` に渡す

**File:** `e2e/conftest.py:268-270`

**Issue:** Phase 7 で `_write_sekka_conf` の型シグネチャが `dict_db` / `user_dict_db` ともに `Union[Path, str, _OmitLine]` に拡張された。関数のドキュメントコメント（`:257-263`）は「`str` を受け付ける理由」として D-133 の v1.0 旧既定値（`dict_path` 側でのみ実際に使われている）しか説明していないが、`user_dict_db` にも同じ型が許可されている。

`user_dict_db` が `_OmitLine` でなければ、無条件に

```python
Path(user_dict_db).parent.mkdir(parents=True, exist_ok=True)
```

が実行される（`:269`）。これは「隔離 HOME 配下のパスであること」の検証を一切行わない。現状のテストはどれも `user_dict_path` に `str` を渡していない（`OMIT_LINE` か `Path` か省略のみ）ため、いま実際に踏まれる経路ではない。しかし、`dict_path=legacy`（`"/usr/share/fcitx5/sekka/master-dict.db"` という実システムパスの文字列）を渡す既存パターンがすでにこのファイルの中にあり、同じパターンを `user_dict_path` にコピー&ペーストして再利用することは容易に起こり得る。もしテストの実行ユーザーが十分な権限（例えば root で動く CI コンテナ）を持っていた場合、`mkdir(parents=True)` は隔離 HOME の外（実システムの `/usr/share/...` 等）に実際にディレクトリを作成してしまう — これはこのファイル自身の冒頭コメントが明示的に警告している「隔離のつもりが実デスクトップに影響してしまう」事故そのものの類型である。`env_overrides` には許可リスト＋起動前アサーションという明示的なガードがあるのに対し、こちらには対応するガードが無い。

**Fix:** `user_dict_db` の型を実際に使われている `Union[Path, _OmitLine]` に戻すか、`str` を許可し続けるならこのファイル自身の哲学（隔離 HOME 配下であることを事前に検査してから書き込む）に合わせて次のような防御を入れる。

```python
if not isinstance(user_dict_db, _OmitLine):
    user_dict_db_path = Path(user_dict_db)
    assert user_dict_db_path.is_absolute(), (
        f"user_dict_db は絶対パスであるべき: {user_dict_db!r}"
    )
    user_dict_db_path.parent.mkdir(parents=True, exist_ok=True)
    lines.append(f"UserDictionaryPath={user_dict_db}\n")
```

または、呼び出し元（`fcitx5_launcher` / `sekka_restart_session_factory`）側で `user_dict_path` が `str` のとき隔離 HOME 配下であることを assert する。

## Info

### IN-01: `user_dict_path` のフォールバック判定を `or` から `is None` に変えたことで空文字列の扱いが暗黙に変わった

**File:** `e2e/conftest.py:871-875`

**Issue:** 旧実装は `user_dict_path or (isolated_home / ".local" / "share" / "sekka" / "user-dict.db")` で、falsy な値（`None` だけでなく空文字列や空 `Path`）すべてが既定パスへフォールバックしていた。新実装は `... if user_dict_path is None else user_dict_path` で、`None` だけをフォールバックのトリガーとする。

`Path` オブジェクトは通常 falsy にならないため既存の呼び出し（`test_learning_persistence.py` 等）には影響しないが、この変更自体の理由（「`user_dict_path=""` を渡したときの挙動が変わる」こと）はコメントに書かれていない。`OMIT_LINE` と `None` の意味の衝突を避けるための変更であることは書かれているが、空文字列ケースの挙動変化は副産物であり、意図的な仕様として記録されていない。

**Fix:** コメントに一言、「空文字列 `""` は以前は既定パスへフォールバックしていたが、現在は `_write_sekka_conf` へそのまま渡される（`UserDictionaryPath=` という空行になる）」ことを明記しておくと、将来この関数を読む人が動作の変化に気づける。

### IN-02: `test_旧既定値の...` だけ実プロセスの `XDG_DATA_DIRS` を独立検証していない

**File:** `e2e/test_dictionary_search.py:294-364`

**Issue:** 同じファイル内の他のテスト（`test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる`、`test_探索で辞書が見つからないとき...`）は `_process_environ(session.proc.pid)` で実際に起動した fcitx5 プロセスの `XDG_DATA_DIRS` が `env_overrides` の値と一致することを直接検証しているが、`test_旧既定値のDictionaryPathは探索に読み替えられGetConfigは空を返しconfは書き戻されない` にはこの検証が無い。

このテストは `_wait_for_log_line` でユニークな一時パス（`prefix_dict`）を含むログ行の出現を要求しており、機能的な意味では十分に強いアサーションになっている（`env_overrides` が実際に効かなければこのログ行は出ず、テストはタイムアウトで確実に失敗する）ため vacuous pass のリスクは無いが、同一ファイル内で検証の厚みに一貫性が無い。

**Fix:** 一貫性のため、他の3テストと同様に `actual_env = _process_environ(session.proc.pid)` と `XDG_DATA_DIRS` の一致検証を追加する。

---

_Reviewed: 2026-09-27T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_

---

## オーケストレータ注記（WR-01 の再確認）

WR-01 の前提は成り立たない可能性が高い。探索モードの候補列は `resolveMasterDictionaryCandidates()` が
`paths().locateAll(StandardPathsType::PkgData, …)` で作っており（`fcitx5-sekka/src/sekkadictpath.cpp`）、
`locateAll` は**実在するファイルだけ**を返す。したがって `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db` が
存在しない場合、それは `walk.attempts` に入らず、`NotFound` の個別通知は出ない。探索モードで `NotFound` が
出るのは、locate した後に開くまでの間にファイルが消えた場合（Phase 6 で持ち越した WR-01 TOCTOU）に限られる。
README の記述は現行実装と一致しているとみなし、文書修正は行わない。最終判断は検証（07-VERIFICATION.md）に委ねる。
