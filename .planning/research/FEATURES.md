# Feature Research

**Domain:** 日本語入力メソッド（fcitx5 IME）— v1.2 不具合修正（確定+転送で消える問題／候補ウインドウ中の BackSpace／学習した曖昧候補の順位）
**Researched:** 2026-09-27
**Confidence:** MEDIUM〜HIGH（本家 kiyoka/sekka は `master @ 0f73ee9`（2026-05-16、本プロジェクトが既に参照しているコミットと同一）を直接 clone して該当行を確認 = HIGH。ddskk（skk-dev/ddskk `master`）も直接 clone して確認 = HIGH。Mozc/Anthy/libkkc の一般的挙動はコード未確認の一般知識 = LOW〜MEDIUM、本文中で明示）

各所見には次のラベルを付ける: **[原本Sekka]**（kiyoka/sekka のコードを直接確認）／**[現行(D-xx)]**（本プロジェクトの決定）／**[他IME]**（SKK系・非SKK系の一般的挙動）。

---

## 前提: 本家の実行アーキテクチャそのものが違う

3トピックすべてに関わる大前提。**本家 Sekka は Emacs のバッファそのものの上で動くミニマルモード**であり、`sekka-select-mode-map`／`sekka-mode-map` は「明示的にバインドしたキーだけ横取りし、それ以外は Emacs のデフォルト処理（`self-insert-command`／`delete-backward-char`）に落ちる」設計（`emacs/sekka.el:125-150`）。一方 fcitx5-sekka は preedit ベースで、キーごとに「自分が消費する（confirm/forward を能動的に決める）」か「素通しする」かを毎回明示的に決めなければならず、Emacs のような「バインドしなければ何もしない」という第三の選択肢がない。したがって本家の「未バインド＝何もしない」は、我々のアーキテクチャでは直接の対応物を持たない。本家の挙動を「動作の意図」として参照しつつ、実現方法は fcitx5 の preedit モデルに合わせて選び直す必要がある——これは D-08（即確定→遅延コミットへの再設計）と同じ構造の課題。

---

## Topic 1: 候補ウインドウ表示中の BackSpace

### [原本Sekka]

`sekka-select-mode-map`（`emacs/sekka.el:131-150`）には BackSpace/DEL/`C-h` のバインドが一切ない：

```elisp
(defvar sekka-select-mode-map
  (let ((map (make-sparse-keymap)) (i 0))
    (while (<= i ?\177)
      (define-key map (char-to-string i) #'sekka-kakutei-and-self-insert))
    ...
    (define-key map "\C-m" #'sekka-select-kakutei)
    (define-key map "\C-g" #'sekka-select-cancel)
    (define-key map "q"    #'sekka-select-cancel)
    ...))
```

`?\177` は DEL (0x7F) だが、ループは `0..0x7F` の**印字可能文字**を `sekka-kakutei-and-self-insert` にバインドする意図で、DEL 自体は特別扱いされていない（テストコード `emacs/sekka-tests.el` にも DEL 固有のテストはない）。よって候補選択中に BackSpace/DEL を押すと、Sekka の minor-mode-map をすり抜けて Emacs のグローバルな `delete-backward-char` が実行される。候補は `sekka-fence-start`/`sekka-fence-end` マーカー間にバッファへ直接書かれている（`sekka-select-update-display` → `sekka-display-function`、`emacs/sekka.el:513-518`）ため、DEL は**そのフェンス内テキスト（表示中の候補語）の最後の1文字を普通に削除するだけ**で、「候補選択のキャンセル」でも「確定して転送」でもない。次のキー入力で表示が再描画されるまで、その削除がどう扱われるかはコード上明示されていない（fence 更新関数からは呼ばれない独立した編集）。

**結論**: 本家には「BackSpace＝候補選択のキャンセル」も「BackSpace＝確定して転送」も存在しない。バッファ直書きという実装がたまたま「表示中候補の末尾を編集できる」という副作用を生んでいるだけで、意図された仕様ではない。fcitx5 の preedit モデルにこの挙動を移植する意味のある対応物はない。

### [他IME] ddskk（skk-dev/ddskk, `master` を直接確認）

Sekka とは別の SKK 実装だが、同じ「▼候補選択モード」という概念を持つ最も近い先行例。`skk-delete-backward-char`（`skk.el:1636-1670`）が BackSpace/DEL に明示的にバインドされており、変数 `skk-delete-implies-kakutei`（既定値 `t`、`skk-vars.el:1532`）で分岐する：

```elisp
(defcustom skk-delete-implies-kakutei t
  "*Non-nil であれば、▼モードで BS を押すと、前の一文字を削除し確定する。
nil であれば、一つ前の候補を表示する。
シンボル `dont-update' であれば、個人辞書を更新しない。

なお、この変数の値にかかわらず、候補一覧を表示しているときの BS 打鍵は
前候補(群)の表示になる。"
  ...)
```

- 既定（`t`）: ▼モードで BS → 表示中候補語の末尾1文字を削除し、その場で確定（`skk.el:1645-1670`）。ただし「削除」はバッファ上の候補語自体の編集であり、fcitx5 の「確定してから素の BackSpace をアプリへ転送する」（＝別の1文字を消す）とは意味が違う。
- `nil`: ▼モードで BS → **前の候補へ戻る**（`skk-previous-candidate`、次候補キーの逆方向。キャンセルではなく巡回）。
- **変数の値に関わらず**: 複数候補が一覧表示されているとき（`*候補一覧*` 相当）は BS は常に「前候補(群)表示」——つまりキャンセルでも転送でもない、候補間の逆方向ナビゲーション。

**結論**: ddskk でも「BackSpace＝確定して素のキーを外部へ転送する」という選択肢は存在しない。BS は常に候補選択の内部で完結する操作（削除して確定 or 前候補へ）であり、「フォーカスの外（アプリ本体）に何かを漏らす」設計にはなっていない。

### [他IME] Mozc / Anthy / libkkc（一般知識、コード未確認 — LOW〜MEDIUM）

日本語 IME 全般（Google 日本語入力/Mozc、Anthy、libkkc など、fcitx5-sekka と同じ「preedit＋別ウインドウの候補リスト」アーキテクチャを取るもの）では、変換候補表示中の BackSpace は一般に「変換前の読み（preedit のかな）編集状態に戻り、読みの最後の1文字を消す」という「巻き戻し」型の挙動が広く採用されている。これはキーストロークをアプリへ横流しする設計ではなく、IME 内部で完結する。この記述は実装ソースで確認していないため、確度は LOW〜MEDIUM（一般的な日本語入力の UX 慣習としての知識）。

### [現行(D-09/D-13)]

`libsekka/src/capi.rs:95-156`（`handle_selecting_key`）の D-09 テーブルに BackSpace は含まれず、「その他のキー」として D-09 のコメント通りに扱われる。`capi.rs:381-394` で「確定 (`confirm()`) → `dispatch_input` に同じキーを再投入」となり、`dispatch_input`（`capi.rs:183-219`）の D-13 分岐で「flush 済みなら BackSpace をそのままアプリへ転送」になる。結果、候補確定＋直後の BackSpace 転送＝確定語の末尾1文字が消えるのが「仕様どおり」の想定挙動だが、報告された症状は確定語**まるごと**消えており、これは todo が指摘する通り「確定と転送の順序保証が崩れている」という**別の bug**（Topic 1 の論点とは独立）が絡んでいる可能性が高い。

### 評価: table stakes / differentiator / anti-feature

| 選択肢 | 分類 | 根拠 |
|--------|------|------|
| BackSpace で候補選択をキャンセルし、preedit（読み）を保持したまま Input 状態へ戻す | **Table stakes** | 原本にも ddskk にも一致するものはないが、「BS がアプリへキー漏れしない」という不変条件は両者に共通する。preedit ベース IME（Mozc/Anthy/libkkc 系）の一般的期待にも合致し、症状1・2 の根本原因（確定＋転送でテキストが消える）を BackSpace の経路からも遮断できる |
| BackSpace で候補を1つ前に戻す（ddskk の `skk-delete-implies-kakutei=nil` 相当、既存の `Ctrl+p`/`prev_candidate` と同じ効果） | **Differentiator（弱）** | 本家 Sekka 自体には存在しないが ddskk には存在する。実装コストは低い（`prev_candidate()` を呼ぶだけ）が、`Ctrl+p` と機能が重複し、「BS＝1文字消す」という一般ユーザーの直感と食い違う |
| 現行どおり「確定して BackSpace をアプリへ転送する」を維持する | **Anti-feature** | 本家にもddskkにも他の主要IMEにも対応物がなく、しかもキー転送の順序保証（症状1・2の根本原因）に依存しているため壊れやすい。ユーザー報告（症状1）の直接の原因 |
| 候補選択中の BackSpace で「表示中候補の文字列そのものを1文字削る」（ddskk 既定 `t` の直訳） | **Anti-feature（この一択のみでは）** | fcitx5 の候補はテキストではなく `SekkaCandidateList`（`fcitx5-sekka`）の項目であり、「候補文字列自体を編集する」概念が UI 上に存在しない。本家がバッファ直書きだから成立した挙動で、preedit モデルには移植不可能 |

**複雑度**: 低（`handle_selecting_key` に1分岐追加、または D-09 テーブルへ BackSpace を `cancel()` 相当として追加するだけ）。**依存関係**: Topic 1 の決定は Topic 2/3 と独立。ただし「確定＋転送の順序保証」自体のバグ（todo 記載の共通原因）は Topic 1 の決定に関わらず別途調査・修正が必要。

---

## Topic 2: 未変換ローマ字保持中の記号キー（例: `+`）

### [原本Sekka]

`sekka-skip-chars`（`emacs/sekka.el:122`）:

```elisp
(defvar sekka-skip-chars "=a-zA-Z0-9.,@:`\\-+!\\[\\]?;'")
```

`` ` `` と `+` は**含まれている**。ただしこれは「変換対象の読みとして後方スキャンする文字集合」（`sekka-skip-chars-backward`、`emacs/sekka.el:972-979`）であって、キー入力のフィルタではない——Emacs バッファなので、バインドされていない文字キーは Emacs 標準の `self-insert-command` でそのままバッファに挿入される。つまり「Ctrl」と打った後に `+` を押しても、Sekka 側の分岐は一切発生せず、ただの文字 `+` がバッファに挿入されて `"Ctrl+"` という地の文字列になるだけ。

`+` と `` ` `` が意味を持つのは変換トリガー（`sekka-rK-trans-key`、既定 `\C-j`）を押した**その瞬間**、`sekka-henkan`（`emacs/sekka-henkan.el:353-423`）内でのみ:

```elisp
;; 大文字を含む → 漢字変換
((string-match-p "[A-Z`+]" keyword)
 (let ((k (sekka-henkan--string-downcase-first keyword)))
   (if (string-match-p "[a-z][A-Z`+]" k)
       ;; 送りあり
       ...)))
```

`[A-Z\`+]` は「大文字」と同格の**送り仮名開始マーカー**として扱われる（`emacs/sekka-henkan.el:371,373` および `sekka-henkan--okuri-ari` 内の正規表現 `"\\`\\([a-z]\\)\\([a-z^-]*\\)\\([A-Z\`+]\\)\\([a-zA-Z]*\\)\\'"`、`emacs/sekka-henkan.el:196`）。つまり `` ` ``/`+` は「Ctrl-J を押した時点で解釈される送り仮名マーカー」であり、**タイプ中は単なる文字**という二段構えになっている。

**本プロジェクトのコード内コメントの訂正**: `libsekka/src/capi.rs:60-63` の `is_romaji_char` ドキュメントコメントは「`` ` ``/`+` は送り仮名マーカーなので未実装のため受け付けていない」としているが、これは**タイプ中の挙動については誤り**——本家ではタイプ中は普通の文字としてバッファに入る。送り仮名マーカーとして特別扱いされるのは変換（henkan）実行時のみであり、「未実装だから受け付けない」という理由づけは、少なくとも「バッファへの蓄積」フェーズについては本家の実態と一致しない。

### [現行(D-03/D-20/D-21)]

`is_romaji_char`（`libsekka/src/capi.rs:67-84`）は `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-` と英数字は受け付けるが、`` ` `` と `+` と `=` は含めていない。そのため `+` は `dispatch_input`（`capi.rs:183-219`）の「その他のキー」分岐（`capi.rs:206-210`）に落ち、`commit_raw_romaji()` で romaji バッファの中身（"Ctrl"）をそのまま確定し `forward_key = true` にする。ここで確定＋転送の順序が崩れると（Topic 1 と共通の疑い）、"Ctrl" が消えて `+` だけが届く。

### [他IME]（一般知識 — LOW〜MEDIUM）

Mozc/Anthy/libkkc など fcitx5 上で preedit を使う IME は、一般に「未変換のローマ字/かなバッファ」に対して、変換トリガーやコミット系キー（Enter、Space、方向キーなど）以外の**印字可能文字は原則バッファへ追記される**（バッファを強制確定させて即座にアプリへ渡す、という設計は稀）。記号1文字ごとに「確定してアプリへ転送する」という現行の `is_romaji_char` 方式は、他の多くの IME の「明示的なコミットキーでのみ確定する」方式より積極的（aggressive）である。

### 評価: table stakes / differentiator / anti-feature

| 選択肢 | 分類 | 根拠 |
|--------|------|------|
| `` ` `` と `+`（および `=`）を `is_romaji_char` に追加し、romaji バッファへの蓄積対象にする | **Table stakes** | 本家の `sekka-skip-chars` に完全一致。タイプ中に「地の文字列として保持される」という本家の実際の挙動を再現でき、症状2（"Ctrl" が消える）を経路自体（commit_raw_romaji + forward）から回避できる。ただし `=`/`` ` ``/`+` を変換実行時に本家同様「送り仮名マーカー」「フレーズ検索プレフィックス」として解釈する機能（`sekka-henkan--okuri-ari` の `[A-Z\`+]` 分岐、`=` プレフィックスのフレーズ検索）は本 milestone の対象外（新機能追加なし、PROJECT.md 前提）。蓄積のみ先に直し、解釈は将来のtodo | 
| 現行どおり `+`/`` ` `` を「その他のキー」として即座に確定＋転送する | **Anti-feature** | 本家の実際のタイプ中挙動（ただの文字としてバッファに残る）と矛盾し、症状2 の直接原因。コード内コメントの前提（「未実装の送り仮名マーカーだから拒否」）も本家のタイプ中挙動としては誤り |
| `=`/`` ` ``/`+` の変換時解釈（フレーズ検索・送り仮名マーカー）まで実装する | **将来検討（本milestone対象外）** | PROJECT.md の前提「新機能は入れない」に反する。蓄積を直すだけで症状2 は解消できるため、解釈機能の実装は分離できる |

**複雑度**: 低（`is_romaji_char` のマッチ対象に3文字追加するだけ）。**依存関係**: Topic 1 と同じく「確定＋転送の順序保証」バグの調査結果次第で、この修正だけで症状2 が解消するか、順序保証側の修正も必要になるかが決まる（todo の「共通点と見立て」参照）。

---

## Topic 3: 学習した曖昧候補が完全一致候補を追い越す

### [原本Sekka] — 構造的に「完全一致」と「曖昧一致」は別リストであり、学習は tier を跨がない

`sekka-henkan--okuri-nashi`（`emacs/sekka-henkan.el:83-140`）が実際の候補生成・結合ロジック:

```elisp
(let* (...
       (exact-result nil)
       (approx-result nil)
       ...)
  ;; 1. 完全一致検索 (ひらがな読みでの sekka-jisyo-get)
  ;; 1b. JW スコア=1.0 の結果を完全一致扱いで追加
  (setq exact-result (nreverse exact-result))
  ;; 2. 曖昧検索 (SymSpell, distance > 0 のみ)
  ;; 2b. JW スコア<1.0 の結果を曖昧検索扱いで追加
  (setq approx-result (nreverse approx-result))
  ;; 完全一致を優先、曖昧検索結果を後ろに
  (let ((result (append exact-result approx-result))) ...))
```

`exact-result` と `approx-result` は**別々のリストとして構築され、`append` で単純連結される**（`emacs/sekka-henkan.el:137`）。周波数・学習・スコアいずれによっても、この2つのグループの順序が入れ替わることはない——ソートキーの1つとして「tier」があるのではなく、**構造として2つの配列を連結しているだけ**。

学習（`sekka-jisyo-kakutei`, `emacs/sekka-jisyo.el:479-509`）はこれとは独立した仕組みで、「確定した単語を、**その読み（key）自身の候補リストの先頭へ移動する**」だけ:

```elisp
(defun sekka-jisyo-kakutei (key tango)
  "確定した TANGO を KEY の候補の先頭に移動する.
   ユーザー辞書に保存する."
  (let* ((val (sekka-jisyo-get key)))
    (when val
      (let* ((candidates (sekka-jisyo--split-candidates val))
             (matched  ...) (others ...))
        (when matched
          (let ((new-val (concat "/" (mapconcat #'identity (append matched others) "/") "/")))
            (puthash key new-val sekka-user-jisyo-hash)
            (sekka-jisyo--save-user-entry key new-val)
            tango))))))
```

`Moto`→`元` を確定すると、ユーザー辞書内の**「もと」というキーの値そのもの**が「元/…」の順に書き換わる。この効果が現れるのは「もと」というキーが**再度引かれたとき**（`sekka-jisyo-get "もと"`）だけ。`Ato` を入力したときの経路は:
1. 完全一致検索: `あと` というキーで `sekka-jisyo-get` → 「後」等（`もと` の学習とは無関係）→ `exact-result`
2. 曖昧検索（SymSpell, distance>0）: `あと` の近傍キーとして `もと` がヒットすれば `sekka-jisyo-get "もと"` を呼ぶ → その時点で学習済みの「元/…」が返る → `approx-result`
3. `(append exact-result approx-result)` により **`後`（exact）は常に `元`（approx）より前に来る**

つまり本家では、**学習は「そのキー自身の候補順」しか書き換えず、しかも完全一致グループと曖昧一致グループの境界は学習やスコアと無関係に絶対的**。今回の bug（`元` が `後` を追い越す）に相当する状況は、本家の構造では原理的に起こり得ない。

`sekka-jisyo-approximate-search`（SymSpell, `emacs/sekka-jisyo.el:403-433`）のソートも純粋に「編集距離昇順、同距離なら送りありキーを後回し」であり、頻度は一切関与しない。`sekka-jisyo-jarowinkler-search`（`emacs/sekka-jisyo.el:435-453`）もスコア降順のみ。学習（頻度）がソートキーに混ざるのは「そのキー自身の候補文字列内」だけで、tier 間の比較には一切登場しない。

### [他IME]（一般知識 — LOW〜MEDIUM）

多くの学習機能付き日本語IME（Google日本語入力、ATOK 等）でも、「学習・頻度によるブースト」は同一の変換候補プール内（同じ読みに対する複数の変換候補間）で効くのが通例で、**タイプミス訂正（曖昧一致）で拾った候補が、別の読みの完全一致候補を追い越す**という設計は一般的でない——曖昧一致自体が「本来意図しなかった読みからの救済」という性質上、優先度は完全一致より低く保つのが安全側の設計とされる。この記述はソース未確認の一般的知見（LOW〜MEDIUM）。

### [現行(D-96, `libsekka/src/candidate.rs:107-127`)]

```rust
candidates.sort_by(|a, b| {
    group_rank(&a.kind, mode).cmp(&group_rank(&b.kind, mode))
        .then_with(|| b.frequency.cmp(&a.frequency))   // ← frequency が tier より先
        .then_with(|| a.tier.cmp(&b.tier))
        .then_with(|| b.score.partial_cmp(&a.score)...)
});
```

`group_rank`（かな/カナ/漢字/全角/半角の大分類）は本家の「1グループにまとめる」（D-07）と対応するが、その1グループの中で **frequency（学習頻度）を tier（完全一致/SymSpell/JW<1.0）より先に比較する**設計（D-96のコメントいわく「学習済み候補がグループ内で勝つ既存挙動を維持するため」）が、本家には存在しない「学習が tier 境界を跨いで効く」状態を作っている。さらに `context.rs:96-113`（`merge_candidate`）で頻度を最大値マージする実装が、`あと`/`もと` のように編集距離1の異なる読みから来た候補同士でも同じ `frequency` フィールドの比較にさらされる状況を生んでいる。

### 評価: table stakes / differentiator / anti-feature

| 選択肢 | 分類 | 根拠 |
|--------|------|------|
| tier を frequency より先に比較する（todo の案(a): `group_rank → tier → frequency → score`） | **Table stakes** | 本家の「完全一致グループが曖昧一致グループより常に先」という絶対的な構造的分離に最も近い。学習はあくまで tier 内でのみ効き、tier を跨いで曖昧候補が完全一致を追い越すことはなくなる。実装は `sort_candidates` の2行の順序を入れ替えるだけ |
| fuzzy 経由（tier≥1）の候補は頻度を無視する（案(b)） | **Differentiator（案(a)と同値の結果になりやすい）** | 案(a)より局所的な変更だが、結果的に本家と同じ「曖昧一致は距離/スコアのみで並ぶ」を再現する。tier 0 内の学習（頻度によるブースト）は残せる点で本家の「そのキー自身の候補順書き換え」に近い |
| 学習キーを「入力した綴り→単語」にする（案(c)） | **Anti-feature（単独では不十分）** | 症状2（`Ato`→`後`より`元`が優先）は解消するが、症状1（同じ綴りの再入力で学習が効かない）は残ると todo 自身が認めている。本家の学習キーは「読み（辞書キー）→候補リスト」であり、本家に忠実でもない |
| 現行どおり frequency を tier より先に比較する | **Anti-feature** | 本家に対応物がなく、todo が報告する2つの症状（同じ綴りの再入力、別綴りでの誤優先）両方の直接原因 |

**複雑度**: 低〜中（案(a)は `sort_candidates` の順序入れ替えのみで低。案(b)は tier によって頻度比較を分岐させる必要がありやや複雑。回帰テスト追加は必須——`sorting_with_combined_conditions` 等の既存テスト（`candidate.rs:780-817`）が「frequency > tier」を前提にしているため、決定に応じて書き換えが要る）。**依存関係**: Topic 1/2 とは独立。ただし案(a)を採用する場合、`candidate.rs` のテスト群（`a_lower_tier_wins_and_is_compared_between_frequency_and_score` など、D-96 由来のテスト名にその決定が刻まれている）の名前とコメントも同時に更新する必要がある（決定の履歴を追えなくする更新は避ける）。

---

## Feature Dependencies

```
Topic 1 (BackSpace 再決定)          — 独立。ただし「確定+転送の順序保証」調査結果と一部原因を共有
Topic 2 (`+`/`` ` `` の蓄積対象化)  — 独立。同上、順序保証調査と一部原因を共有
Topic 3 (tier vs frequency)         — 完全に独立。sort_candidates のみに閉じる

[確定+転送の順序保証バグ調査] ──共通原因の可能性──> [Topic 1 の症状1]
[確定+転送の順序保証バグ調査] ──共通原因の可能性──> [Topic 2 の症状2]
```

### Dependency Notes

- **Topic 1 と Topic 2 は「確定+転送の順序保証」調査に依存する可能性がある**: todo（`2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`）が指摘する通り、両症状とも「確定してから転送する」経路を通っており、フロントエンド（surroundingText 有無、XIM/Wayland text-input の違い）に依存した順序崩れが真因である疑いが残っている。Topic 1/2 の決め直し（BackSpace の再決定、`+`/`` ` `` の蓄積対象化）はいずれも「そもそも確定+転送の経路に入らないようにする」対症療法としても機能するため、順序保証バグそのものの原因特定と並行して進められる。
- **Topic 3 は Topic 1/2 と無関係**: `sort_candidates` はキー入力の状態機械と独立したロジックであり、いつ着手してもよい。

## MVP Definition（v1.2 の範囲内での優先度）

### Launch With（このmilestoneで必須）

- [ ] Topic 3: tier を frequency より先に比較する（案(a)） — 報告された2症状のうち major（`Moto`→`元` 学習後の `Ato`）を解消する直接的な修正で、本家の構造にも最も忠実
- [ ] Topic 2: `` ` ``/`+` を `is_romaji_char` に追加 — 本家の実際のタイプ中挙動（`sekka-skip-chars`）に一致し、症状2の経路を遮断
- [ ] Topic 1: BackSpace を「候補選択のキャンセル（Input 状態へ戻る、preedit 保持）」として D-09 テーブルへ追加 — 本家に直接対応物はないが、「BS がアプリへキー漏れしない」という ddskk 含む他IMEとの共通点を満たし、症状1の経路を遮断

### Add After Validation（v1.2 内で余裕があれば）

- [ ] 「確定+転送の順序保証」自体の根本原因特定（todo の Solution 手順1〜2） — Topic 1/2 の対症療法が効いた後も、他のキー（BackSpace/記号以外）で同種の順序崩れが起きる可能性が残るため

### Future Consideration（v1.2 対象外）

- [ ] `=`（フレーズ検索プレフィックス）、`` ` ``/`+` の送り仮名マーカーとしての変換時解釈 — 新機能追加になるため PROJECT.md の前提外
- [ ] 単語登録機能（`Ctrl+R` 相当） — todo に明記の通り対象外

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|----------------------|----------|
| Topic 3: tier before frequency | HIGH（誤変換の学習が拡散する不具合の直接修正） | LOW | P1 |
| Topic 2: `` ` ``/`+` を蓄積対象に | HIGH（確定文字列消失の直接原因の一つ） | LOW | P1 |
| Topic 1: BackSpace を Selecting キャンセル扱いに | HIGH（確定文字列消失のもう一つの直接原因） | LOW | P1 |
| 確定+転送の順序保証バグの根本原因特定 | MEDIUM（対症療法後の再発防止） | MEDIUM〜HIGH（実機調査が必要） | P2 |
| `=`/送り仮名マーカーの変換時解釈 | LOW（本milestoneのゴールに寄与しない） | MEDIUM | P3（対象外） |

## Competitor Feature Analysis

| 論点 | 本家 kiyoka/sekka | ddskk | 現行 fcitx5-sekka（D-xx） | 推奨（v1.2） |
|------|--------------------|-------|-----------------------------|--------------|
| 候補選択中の BackSpace | 未バインド→Emacsデフォルトでフェンス内文字を削除（意図された仕様ではない） | 既定: 候補語末尾を削除して確定／設定変更で前候補へ戻る。複数候補一覧表示中は常に前候補へ | 確定して素の BackSpace をアプリへ転送（D-09/D-13） | Selecting をキャンセルし Input 状態へ戻す（新規決定、両者との共通点＝「キー漏れさせない」を満たす） |
| 未変換バッファ中の `+`/`` ` `` | ただの文字としてバッファへ蓄積。変換実行時のみ送り仮名マーカーとして解釈 | （Sekkaと無関係の別実装のため対象外） | 「その他のキー」として即座に確定+転送（D-03） | `is_romaji_char` に追加し蓄積対象にする（解釈機能は対象外） |
| 完全一致 vs 曖昧一致の優先順位 | 構造的に別リストを `append`。学習・頻度は tier 境界を跨がない | （未確認） | frequency が tier より先（D-96） | tier を frequency より先にする |

## Sources

- **[原本Sekka, HIGH]** kiyoka/sekka, commit `0f73ee9dc98f8ed5214e9a4013505e9ff3e05015`（2026-05-16、本プロジェクトの既存ポート元コミットと同一）を `git clone` して直接確認:
  - `emacs/sekka.el:113-156`（`sekka-select-mode-map`／`sekka-mode-map` のキーバインド）
  - `emacs/sekka.el:507-540`（`sekka-kakutei-and-self-insert`／`sekka-select-kakutei`）
  - `emacs/sekka.el:122`（`sekka-skip-chars`）
  - `emacs/sekka-henkan.el:83-140`（`sekka-henkan--okuri-nashi`, exact/approx の分離と `append`）
  - `emacs/sekka-henkan.el:190-230`（`sekka-henkan--okuri-ari`, `[A-Z\`+]` マーカー）
  - `emacs/sekka-henkan.el:353-423`（`sekka-henkan`, 大文字/`` ` ``/`+` 判定）
  - `emacs/sekka-jisyo.el:395-433`（`sekka-jisyo-approximate-search`, 距離順ソート）
  - `emacs/sekka-jisyo.el:435-453`（`sekka-jisyo-jarowinkler-search`, スコア順）
  - `emacs/sekka-jisyo.el:479-509`（`sekka-jisyo-kakutei`, キー内 move-to-front 学習）
  - `lib/sekkaserver.rb`（Ruby/Nendo サーバーは旧来のクライアント/サーバー構成の残存物であり、実際の変換・学習ロジック本体は emacs/*.el 側にポートし直されている。DeepWiki の記述にも「pure Emacs Lisp implementation へ進化した」とある）
- **[他IME, HIGH（ddskk本体を直接確認）]** skk-dev/ddskk, `master`:
  - `skk.el:1636-1670`（`skk-delete-backward-char`）
  - `skk-vars.el:1532-1541`（`skk-delete-implies-kakutei` のドキュメント）
- **[他IME, LOW〜MEDIUM（一般知識、ソース未確認）]** Mozc/Anthy/libkkc 等 preedit ベース日本語IMEの一般的な BackSpace・学習優先度の慣習。今後これらの実装を直接調査する場合は改めて一次情報を確認すること。
- **現行実装**: `libsekka/src/capi.rs`, `libsekka/src/context.rs`, `libsekka/src/candidate.rs`, `libsekka/src/dictionary/user_dict.rs`, `libsekka/src/fuzzy.rs`（本プロジェクト）
- `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`
- `.planning/todos/pending/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md`

---
*Feature research for: fcitx5-sekka v1.2（確定挙動と候補順位の不具合修正）*
*Researched: 2026-09-27*
