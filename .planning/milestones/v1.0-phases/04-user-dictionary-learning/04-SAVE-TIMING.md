選択: ②

# D-98 保存タイミングの選択

## 選んだ理由

**② `save()` フックのみ — `SekkaEngine::save()` を override する** を選択する。

1. **sled はすでに常時フラッシュしている。** `UserDict::open` は `sled::open(&path)` を素で呼んでおり
   （`libsekka/src/dictionary/user_dict.rs:43`）、sled クレートの既定 `flush_every_ms: Some(500)`
   （`sled-0.34.7/src/config.rs:238`、Cargo.toml で `sled = "0.34"` を使用）がそのまま効く。加えて
   `sled::Db` の Drop 時フラッシュがある。Task 1 のベースラインが実装ゼロで graceful な2経路とも
   学習が残ったのは、この2つの帰結である。
2. **②が耐久性に足すものは実質ない。** `save()` フックが乗るのは fcitx5 上流既定の
   `AutoSavePeriod`（30分）タイマーと終了時であり、その下で sled が 500ms ごとに落としている。②の
   価値は耐久性ではなく、**明示的なタイミング制御と、保存失敗の可観測化**（D-102 / FR-013）にある。
3. **③が守る経路はすでに構造的に覆われている。** `SekkaEngine::reloadDictionaries()`
   （`fcitx5-sekka/src/sekka.cpp:242-267`）は全 IC に対して
   `sekka_context_set_dictionaries(ctx, nullptr, 0)` を掛けてコンテキスト側の `Arc` クローンを落とし、
   続く `closeDictionaries()` が `sekka_free_dictionary(userDict_)` →
   `drop(Box::from_raw(dict))`（`libsekka/src/capi.rs:659-666`）で最後の `Arc<UserDict>` を落とす。
   そこで `sled::Db` の Drop フラッシュが発火する。③の明示 flush が意味を持つのは
   「`reset(true)` で外し切れなかった `Arc` クローンが残っていた場合」だけで、新しい保証ではなく
   保険である。
4. **①を採らない理由。** 確定1回ごとの同期 flush は 04-02 の prohibition「学習データの保存処理の
   ために、ユーザーのキー入力を止めたり体感できるほど待たせたりしてはならない（D-35 / D-102）」と
   正面から衝突する。①が唯一買える SIGKILL 耐性は、D-100 が意図的に合否線の外へ置いたものである。
5. **`UserDict::save()` はすでに存在する**（`libsekka/src/dictionary/user_dict.rs:64`、中身は
   `self.db.flush()`）。Phase 4 に欠けているのは配線だけ — `Dictionary` トレイトの `save()`、
   `SekkaContext::save_dictionaries()`、そして `sekka_context_save_dictionaries()` の
   `return 0` スタブ（`libsekka/src/capi.rs:887`）を実効化すること。

## Task 1 の実測2行（逐語転記）

```
[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
[D-98ベースライン] 経路=replace 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
```

## 04-04 Task 1 が実装すべき変更点

② を実装する範囲は次の1箇所だけ:

- `fcitx5-sekka/src/sekka.h` / `sekka.cpp` — `SekkaEngine::save()`（`fcitx::AddonInstance::save()`
  の override）を新設し、`sekka_context_save_dictionaries()` を呼ぶ。

Rust 側（`libsekka`）は①③と共通の配線がいずれにせよ必要なので、②の選択下でも以下は実装する
（`UserDict::save()` 自体はすでに存在し `self.db.flush()` を呼ぶだけであることに注意 —
04-04 が新規に書くのは配線であって flush の中身ではない）:

- `Dictionary` トレイトへの既定実装つき `save()` メソッド（`libsekka/src/dictionary/mod.rs`）
- `<UserDict as Dictionary>::save()` の override（`libsekka/src/dictionary/user_dict.rs`。既存の
  `pub fn save(&self)` を trait メソッドとして配線する）
- `SekkaContext::save_dictionaries()` 集約メソッド（`libsekka/src/context.rs`）
- `sekka_context_save_dictionaries()` の実効化（`libsekka/src/capi.rs:887` のスタブを置き換える）

**② では実装しないもの:** `reloadDictionaries()` 内での明示保存呼び出し（③固有）。
`reloadDictionaries()` は上記の 根拠 3 のとおり `Arc` Drop 経由ですでに保存経路を構造的に
通っているため、②の選択下では手を加えない。

## 申し送り（04-05 のドキュメント更新へ）

Phase 4 の永続化は sled の既定フラッシュ（`flush_every_ms: Some(500)` と `Db` の Drop 時フラッシュ）
が担っており、`save()` フックが足すのは明示的なタイミング制御と失敗の可観測化である。
「`save()` を実装したから永続化されるようになった」という書き方は実態と違うので、04-05 の
ドキュメント更新（契約書・spec・CONCERNS）ではこの区別を保つこと。
