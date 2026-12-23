"""ibus-sekka の手確認の手順書と、手確認用の Nix の package・仮想環境の設定を静的に確かめる（M029 SC4・SC5・E9・N4）。

ルート CI の tools-tests は Nix を持たないので、nix を呼ばずにファイルの中身だけを見る。
- 手順書 `ibus-sekka/docs/manual-check.md` に「準備」「入れる前の設定」「確認の表」「外す手順」「記録欄」の節がある。
- 確認の表に E9-1・SC4-1・SC4-2・SC4-3・SC5-1・SC5-2・SC5-3 の行が5列（id・手順・期待・合否・備考）である。
- 準備に `NIX_DISK_IMAGE`・`nixosConfigurations.ibus-sekka-manual-check`・`run-sekka-ibus-vm` がある。
- 記録欄に日付・コミット・nixpkgs の rev・ibus の版・GNOME の版・PR のコメントの欄がある。
- 準備5のマスター辞書の確かめ方が /proc の maps を見る形で、journalctl を使わない。
- E9: 確認の表の7行の合否が「合」か「否」で埋まり、M029 の記録の日付・nixpkgs の rev・版・マスター辞書の
  パスが埋まり、作者が後で書く欄（パッチの後の SC4-2 の打ち直し・入れる前の設定・外す手順の結果）がある。
- ユーザー辞書の注（fcitx5 と同時に動かすと学習しない、知らせは M031。SYNTHESIS User rulings R1）がある。
- N4: ホストの IBus・fcitx5 の設定や dconf に触れる手順が無い。
- M030 SC3・SC4（E7・E8・N4・N5）: 確認の表に M030-CW-1〜2・M030-ED-1〜5 の行が5列であり、期待が SYNTHESIS の
  表示の決定（縦・今のページだけ・`a. ` のラベル・矢印なし・候補の上の1行・その時の第1候補・約 0.4 秒・`削除`・`Esc`）
  どおり。Ctrl-R を M031 まで使わない注・画面のキーボード（OSK）の注がある。記録欄に `### M030 の記録` と
  その項目がある（値の空・非空は見ない）。
- DOCS-AUDIT 5〜8: M029 の記録の入れる前の設定・パッチの後の SC4-2 の打ち直し・外す手順の結果・PR のコメントの
  URL が 2026-12-20 の記録で埋まっている。
- M031 SC2・SC3・SC4（E11・N5）: 確認の表に M031-RG-1・M031-RG-2・M031-CF-1・M031-SS-1・M031-SS-2・M031-NT-1 の
  6行が5列で M030 の行の後にこの順であり、期待が SYNTHESIS の決定（候補の上の1行の「読み 登録 」・今打っている
  区切りだけの下線とカーソル・Enter で確定し次の第1候補・Esc と Ctrl-G で戻る・`Control+space`・次のフォーカス・
  Space を押したままの大文字・単打で空白が1つ・往復・`Sekka: マスター辞書が見つかりません`・`ibus restart`・
  繰り返さない）どおり。Ctrl-R を M031 から打つ注・M031 の注（学習・英字の打ち方・効く時期・往復）がある。記録欄に
  `### M031 の記録` とその項目（外す手順の3項と入れる前の2項は別の行）、`#### 作者の返答の形` の fenced code block が
  ある（値の空・非空は見ない）。設定ファイルは仮想環境の中の `~/.config/ibus-sekka/` だけ。
- M031 E11: 確認の表の M031 の6行の合否が「合」か「否」で埋まり、M031 の記録の日付・確かめたコミット・
  nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL・入れる前の2項・外す手順の3項が埋まっている
  （作者の 2026-12-22 の記録）。
- M032 SC4: 公開 flake `ibus-sekka/flake.nix` の SKK-JISYO.L の commit・SHA256 が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`
  と同じ。パッケージは `meta.isIbusEngine`。ルートの `flake.nix` は入力 `ibus-sekka` と `ibus-sekka-manual-check`・
  `ibus-sekka-engines-check` の2つの構成を持ち、`nix/ibus-sekka-dev.nix`・`packages.ibus-sekka-dev` は無い。
  手順書の準備は公開 flake のパッケージ（`ibus-sekka-0.1.0`）を指す。
- M032 SC3（E6）: M032 の確認の表の全行の合否が「合」か「否」で埋まり、M032 の記録の日付・Ubuntu と IBus と GNOME の版・
  リリースの URL・deb のファイル名・`sha256sum -c` の結果・PR のコメントの URL・入れる前の2項・外す手順の4項が
  埋まっている（作者の 2026-12-23 の記録）。
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANUAL_CHECK = REPO_ROOT / "ibus-sekka" / "docs" / "manual-check.md"
PACKAGE_NIX = REPO_ROOT / "ibus-sekka" / "flake.nix"
OLD_PACKAGE_NIX = REPO_ROOT / "nix" / "ibus-sekka-dev.nix"
VM_NIX = REPO_ROOT / "nix" / "ibus-sekka-manual-check-vm.nix"
ROOT_FLAKE = REPO_ROOT / "flake.nix"
FETCH_SKK_JISYO = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"

SECTIONS = ["準備", "入れる前の設定", "確認の表", "外す手順", "記録欄"]
ROW_IDS = ["E9-1", "SC4-1", "SC4-2", "SC4-3", "SC5-1", "SC5-2", "SC5-3"]
M030_ROW_IDS = ["M030-CW-1", "M030-CW-2", "M030-ED-1", "M030-ED-2", "M030-ED-3", "M030-ED-4", "M030-ED-5"]
M031_ROW_IDS = ["M031-RG-1", "M031-RG-2", "M031-CF-1", "M031-SS-1", "M031-SS-2", "M031-NT-1"]
M031_RECORD_FIELDS = [
    "日付",
    "確かめたコミット",
    "`flake.lock` の nixpkgs の rev",
    "仮想環境の ibus の版",
    "仮想環境の GNOME（gnome-shell）の版",
    "PR のコメントの URL",
    "入れる前の入力ソース",
    "入れる前のフレームワーク",
    "外す手順: 入力ソースの一覧が元に戻ったか",
    "外す手順: 仮想環境を止めたか",
    "外す手順: ディスクのイメージと out-link を消したか",
    "気づいたこと",
]
ALL_ROW_IDS = ROW_IDS + M030_ROW_IDS + M031_ROW_IDS
M030_RECORD_FIELDS = [
    "日付",
    "確かめたコミット",
    "`flake.lock` の nixpkgs の rev",
    "仮想環境の ibus の版",
    "仮想環境の GNOME（gnome-shell）の版",
    "PR のコメントの URL",
    "入れる前の入力ソース",
    "入れる前のフレームワーク",
    "外す手順を行った結果",
    "気づいたこと",
]
PR62_COMMENT_URL = "https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615"
HEADER = ["id", "手順", "期待", "合否", "備考"]


def _doc() -> str:
    return MANUAL_CHECK.read_text(encoding="utf-8")


def _section(name: str) -> str:
    """`## <name>` から次の `## ` の見出しまで（`###` は含める）。"""
    text = _doc()
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"手順書に「## {name}」の節が無い"
    return m.group(1)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _table_rows() -> dict[str, list[str]]:
    rows = {}
    for line in _section("確認の表").splitlines():
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if cells and cells[0] in ALL_ROW_IDS:
            assert cells[0] not in rows, f"確認の表に {cells[0]} の行が2つある"
            rows[cells[0]] = cells
    return rows


def test_sections_exist():
    """手順書に5つの節が、この順で並ぶ。"""
    text = _doc()
    positions = []
    for name in SECTIONS:
        m = re.search(rf"^## {re.escape(name)}$", text, re.M)
        assert m, f"手順書に「## {name}」の節が無い"
        positions.append(m.start())
    assert positions == sorted(positions), f"節の順が {SECTIONS} と違う"


def test_table_header_has_five_columns():
    """確認の表の見出しの行が id・手順・期待・合否・備考 の5列。"""
    headers = [_cells(l) for l in _section("確認の表").splitlines() if l.startswith("| id ")]
    assert headers == [HEADER], f"確認の表の見出しが {HEADER} でない: {headers}"


def test_table_rows():
    """確認の表に E9-1・SC4-1〜3・SC5-1〜3 と M030 の7行と M031 の6行が、どれも5列である。"""
    rows = _table_rows()
    expected = ALL_ROW_IDS
    assert sorted(rows) == sorted(expected), f"確認の表の行が {expected} と違う: {sorted(rows)}"
    for row_id, cells in rows.items():
        assert len(cells) == len(HEADER), f"{row_id} の行が5列でない: {cells}"
        assert cells[1] and cells[2], f"{row_id} の行の手順か期待が空"


def test_sc4_rows_expect_kanji_and_commit_order():
    """SC4-2 は Kanji + Ctrl-J でその時の第1候補（漢字）、SC4-3 は Enter で 漢字 の確定の後に改行が1つ。"""
    rows = _table_rows()
    assert "Kanji" in rows["SC4-2"][1] and "Ctrl-J" in rows["SC4-2"][1]
    assert "第1候補" in rows["SC4-2"][2] and "漢字" in rows["SC4-2"][2]
    assert "Enter" in rows["SC4-3"][1]
    assert "漢字" in rows["SC4-3"][2] and "改行が1つ" in rows["SC4-3"][2]
    assert "Sekka" in rows["E9-1"][2]
    assert "Super+Space" in rows["SC4-1"][1]


def test_sc5_rows_expect_same_as_without_sekka():
    """SC5-1（Enter）・SC5-2（BackSpace）・SC5-3（Ctrl-A）の期待が「Sekka を使わないときと同じ」。"""
    rows = _table_rows()
    for row_id, key in [("SC5-1", "Enter"), ("SC5-2", "BackSpace"), ("SC5-3", "Ctrl-A")]:
        assert key in rows[row_id][1], f"{row_id} の手順に {key} が無い"
        assert "Sekka を使わないときと同じ" in rows[row_id][2], f"{row_id} の期待が素通しの書き方でない"


def test_learning_note_before_table():
    """学習の注が確認の表の前にある（期待は相対の書き方、LESSONS 024）。"""
    section = _section("確認の表")
    note = section.find("学習の注")
    table = section.find("| id ")
    assert 0 <= note < table, "学習の注が確認の表の前に無い"


def test_preparation_names_vm_and_disk_outside_repo():
    """準備に仮想環境の作り方（flake の出力の名前）・起動のスクリプト・NIX_DISK_IMAGE がある。"""
    prep = _section("準備")
    assert "nixosConfigurations.ibus-sekka-manual-check" in prep
    assert "run-sekka-ibus-vm" in prep
    assert re.search(r'NIX_DISK_IMAGE="\$HOME/[^"]+"', prep), "NIX_DISK_IMAGE がリポジトリの外（$HOME の下）を指していない"
    assert "--out-link /tmp/" in prep, "out-link がリポジトリの外に無い"


def test_preparation_finds_master_dict_via_proc_maps():
    """準備5: マスター辞書はエンジンの /proc/<pid>/maps で見る（ibus-daemon はエンジンの標準エラーを捨てる）。"""
    prep = _section("準備")
    assert "grep -i dic /proc/$(pgrep -f engine-sekka)/maps" in prep, "準備5に /proc の maps を見るコマンドが無い"
    for word in ["/proc/", "maps", "pgrep -f engine-sekka", "master-dict.db"]:
        assert word in prep, f"準備5に {word!r} が無い"
    assert "journalctl" not in _doc(), "手順書に journalctl が残っている"


def test_prior_settings_section():
    """N4: 入れる前の設定に入力ソースの一覧と使っているフレームワークの記録がある。"""
    prior = _section("入れる前の設定")
    assert "入力ソースの一覧" in prior
    assert "フレームワーク" in prior


def test_uninstall_section():
    """N4: 外す手順に、入力ソースから外す・仮想環境を止める・イメージと out-link を消すがある。"""
    steps = _section("外す手順")
    assert "Sekka を外す" in steps
    assert "poweroff" in steps or "電源を切る" in steps
    assert "sekka-ibus.qcow2" in steps
    assert "rm -f /tmp/sekka-ibus-vm" in steps


def test_no_host_input_method_settings():
    """N4・N1・M031 N5: ホストの IBus・fcitx5 の設定、dconf に触れる手順と、禁じた起動の形が無い。

    IBus 版の設定ファイル（仮想環境の中の `~/.config/ibus-sekka/`）だけは書いてよいので、`.config/ibus` は
    `ibus-sekka` が続かないものだけを禁じる。
    """
    text = _doc()
    for banned in ["~/.config/fcitx5", ".config/fcitx5",
                   "dconf", "gsettings", "--replace", "dbus-run-session", "nixos-rebuild switch"]:
        assert banned not in text, f"手順書に {banned!r} がある"
    assert not re.search(r"\.config/ibus(?!-sekka\b)", text), "手順書に IBus の設定のディレクトリ（.config/ibus）がある"


def test_record_fields():
    """記録欄に日付・コミット・nixpkgs の rev・ibus の版・GNOME の版・PR のコメントの欄がある。"""
    record = _section("記録欄")
    assert "M029" in record
    for field in ["日付:", "コミット:", "nixpkgs の rev:", "ibus の版:", "GNOME", "PR のコメント"]:
        assert field in record, f"記録欄に {field!r} の欄が無い"


def _record_field(record: str, label: str) -> str:
    """記録欄の `- <label>: <値>` の行の値（行が無ければ失敗）。"""
    m = re.search(rf"^- {re.escape(label)}:(.*)$", record, re.M)
    assert m, f"記録欄に「{label}:」の欄が無い"
    return m.group(1).strip()


def test_e9_table_results_recorded():
    """E9: 確認の表の7行の合否がどれも「合」か「否」で空でない（作者の 2026-12-19 の記録）。"""
    rows = _table_rows()
    for row_id in ROW_IDS:
        assert rows[row_id][3] in ("合", "否"), f"{row_id} の合否が「合」か「否」でない: {rows[row_id][3]!r}"


def test_e9_m029_record_filled():
    """E9: M029 の記録の日付・nixpkgs の rev・ibus の版・GNOME の版・マスター辞書のパスが埋まっている。"""
    record = _section("記録欄")
    assert re.search(r"^### M029 の記録$", record, re.M)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", _record_field(record, "日付")), "日付が YYYY-MM-DD でない"
    assert re.search(r"[0-9a-f]{40}", _record_field(record, "`flake.lock` の nixpkgs の rev")), "nixpkgs の rev が無い"
    assert re.search(r"\d+\.\d+", _record_field(record, "仮想環境の ibus の版")), "ibus の版が無い"
    assert re.search(r"\d+\.\d+", _record_field(record, "仮想環境の GNOME（gnome-shell）の版")), "GNOME の版が無い"
    assert "master-dict.db" in _record_field(record, "マスター辞書のパス（準備 5 の /proc の maps）")
    assert _record_field(record, "気づいたこと"), "気づいたことが空"


def test_e9_author_fields_after_land_exist():
    """E9・N4: 作者が land の後に書く欄（SC4-2 の打ち直し・入れる前の設定の2項・外す手順の結果）がある。

    欄の有無だけを見る（作者が埋めても空でも落ちない）。
    """
    record = _section("記録欄")
    m = re.search(r"^### パッチの後の SC4-2 の打ち直し$(.*?)(?=^### |\Z)", record, re.M | re.S)
    assert m, "記録欄に「パッチの後の SC4-2 の打ち直し」の欄が無い"
    for label in ["日付", "確かめたコミット", "合否", "備考"]:
        _record_field(m.group(1), label)
    m = re.search(r"^### 外す手順を行った結果$(.*?)(?=^### |\Z)", record, re.M | re.S)
    assert m, "記録欄に「外す手順を行った結果」の欄が無い"
    _record_field(m.group(1), "結果")
    prior = _section("入れる前の設定")
    _record_field(prior, "入力ソースの一覧")
    _record_field(prior, "動いている入力メソッドのフレームワーク")


def test_user_dictionary_note_r1():
    """R1: fcitx5 と同時に動かすと後から開いた方は学習しない、M031 から知らせが出る、の注がある。"""
    text = _doc()
    m = re.search(r"fcitx5 と IBus を同時に動かす.*?M031 から.*?「Sekka: ユーザー辞書を開けません」", text, re.S)
    assert m, "ユーザー辞書の注（fcitx5 と同時、M031 からの知らせ）が無い"
    assert "学習しない" in m.group(0)


def test_records_go_to_doc_and_pr():
    """記録は手順書の記録欄と milestone の PR のコメントの両方に載せる（LESSONS 023・024）。"""
    text = _doc()
    assert "PR のコメント" in text and "記録欄" in text


def _subsection(record: str, title: str) -> str:
    """記録欄の `### <title>` から次の `### ` の見出しまで（見出しが無ければ失敗）。"""
    m = re.search(rf"^### {re.escape(title)}$(.*?)(?=^### |\Z)", record, re.M | re.S)
    assert m, f"記録欄に「### {title}」が無い"
    return m.group(1)


def test_m030_rows_after_m029_rows():
    """M030 の7行は M029 の7行の後に、id の順で並ぶ。"""
    ids = [_cells(l)[0] for l in _section("確認の表").splitlines() if l.startswith("|")]
    ids = [i for i in ids if i in ALL_ROW_IDS]
    assert ids == ALL_ROW_IDS, f"確認の表の行の順が違う: {ids}"


def test_m030_candidate_window_rows():
    """SC3・E7: 縦・今のページだけ・`a. `〜`l. ` のラベル・矢印なし・Ctrl-N で入れ替わり・Ctrl-P で戻る。"""
    rows = _table_rows()
    cw1, cw2 = rows["M030-CW-1"], rows["M030-CW-2"]
    assert "Kanji" in cw1[1] and cw1[1].count("Ctrl-J") == 2
    for word in ["縦", "今のページ", "`a. `", "`l. `", "矢印は出ない", "その時の第1候補"]:
        assert word in cw1[2], f"M030-CW-1 の期待に {word!r} が無い"
    assert "Ctrl-N" in cw2[1] and "Ctrl-P" in cw2[1] and "Esc" in cw2[1]
    for word in ["E7", "入れ替わる", "`a. `", "矢印は出ない", "Ctrl-P", "その時の第1候補"]:
        assert word in cw2[2], f"M030-CW-2 の期待に {word!r} が無い"


def test_m030_editor_rows():
    """SC4・E8・N5: ラベル `a`・`l` の確定と改行なし、ガイドの1行と約 0.4 秒、Ctrl-X のプロンプトと Esc、Ctrl-R。"""
    rows = _table_rows()
    ed1, ed2, ed3, ed4, ed5 = (rows[f"M030-ED-{i}"] for i in range(1, 6))
    assert "`a`" in ed1[1] and "E8" in ed1[2] and "改行は入らない" in ed1[2]
    assert "`l`" in ed2[1] and "E8" in ed2[2] and "7番目" in ed2[2] and "改行は入らない" in ed2[2]
    assert "Nihongo" in ed3[1]
    for word in ["候補の上の1行", "その1行だけのポップアップ", "その時の第1候補", "`[日本語]`", "約 0.4 秒",
                 "文書にガイドは入らない"]:
        assert word in ed3[2], f"M030-ED-3 の期待に {word!r} が無い"
    assert "Ctrl-X" in ed4[1] and "Esc" in ed4[1]
    assert "「削除 その時の第1候補（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」" in ed4[2]
    assert "候補の上の1行" in ed4[2] and "文書には何も入らない" in ed4[2]
    assert "Ctrl-R" in ed5[1] and "M031 まで使わない" in ed5[2]
    assert "M030 の時点の行" in ed5[2] and "M031-RG-1" in ed5[2], "M030-ED-5 の期待に M030 の時点の行であることが無い"
    assert ed5[3] == "合" and ed5[4] == "Ctrl-R は打たずに確認を終えた", "M030-ED-5 の M030 の記録が変わった"


def test_m030_notes():
    """Ctrl-R を M031 から打つ注（M030 までは打たなかった）と、確認の表の前の画面のキーボード（OSK）の注・M030 の表示の注・学習の注。"""
    text = _doc()
    assert "Ctrl-R（単語登録）は M031 まで使わない" not in text, "冒頭の「Ctrl-R は M031 まで使わない」の注が残っている"
    assert "M031 から Ctrl-R（単語登録）を打つ" in text
    section = _section("確認の表")
    before_table = section[: section.find("| id ")].replace("\n", "")
    for word in ["画面のキーボード", "OSK", "`Kanji` を何度も確定すると第1候補が変わる", "矢印は出ない",
                 "候補の上の1行", "縦"]:
        assert word in before_table, f"確認の表の前に {word!r} が無い"


def test_m030_record_fields():
    """M030 の記録の項目が Interface contract のとおり1行ずつある（値の空・非空は見ない）。記録は PR のコメントにも。"""
    m030 = _subsection(_section("記録欄"), "M030 の記録")
    for label in M030_RECORD_FIELDS:
        _record_field(m030, label)
    assert "PR" in m030 and "コメント" in m030 and "final review の" in m030


def test_m030_table_results_recorded():
    """E7・E8: 確認の表の M030 の7行の合否がどれも「合」か「否」で空でない（作者の 2026-12-20 の記録）。"""
    rows = _table_rows()
    for row_id in M030_ROW_IDS:
        assert rows[row_id][3] in ("合", "否"), f"{row_id} の合否が「合」か「否」でない: {rows[row_id][3]!r}"


def test_m030_record_filled():
    """E7・E8: M030 の記録の日付・コミット・nixpkgs の rev・版・PR のコメントの URL・入れる前の設定・外す手順の結果が埋まっている。"""
    m030 = _subsection(_section("記録欄"), "M030 の記録")
    assert re.match(r"\d{4}-\d{2}-\d{2}", _record_field(m030, "日付")), "日付が YYYY-MM-DD でない"
    assert re.match(r"[0-9a-f]{7,40}", _record_field(m030, "確かめたコミット")), "確かめたコミットが SHA でない"
    assert re.search(r"[0-9a-f]{40}", _record_field(m030, "`flake.lock` の nixpkgs の rev")), "nixpkgs の rev が無い"
    assert re.search(r"\d+\.\d+", _record_field(m030, "仮想環境の ibus の版")), "ibus の版が無い"
    assert re.search(r"\d+\.\d+", _record_field(m030, "仮想環境の GNOME（gnome-shell）の版")), "GNOME の版が無い"
    assert re.match(
        r"https://github\.com/YuSabo90002/sekka-workspace/pull/\d+#issuecomment-\d+",
        _record_field(m030, "PR のコメントの URL"),
    ), "PR のコメントの URL が無い"
    for label in ["入れる前の入力ソース", "入れる前のフレームワーク", "外す手順を行った結果"]:
        assert _record_field(m030, label), f"M030 の記録の「{label}」が空"


def test_m029_records_filled_2026_12_20():
    """DOCS-AUDIT 5〜8: 入れる前の設定・SC4-2 の打ち直し・外す手順の結果・PR のコメントの URL が埋まっている。"""
    prior = _section("入れる前の設定")
    prior = prior[prior.index("M029 の記録（") :]
    assert _record_field(prior, "入力ソースの一覧") == "US"
    framework = _record_field(prior, "動いている入力メソッドのフレームワーク")
    assert "ibus-with-plugins-1.5.33" in framework and "なし" in framework
    record = _section("記録欄")
    m029 = _subsection(record, "M029 の記録")
    assert _record_field(m029, "PR のコメントの URL").startswith(PR62_COMMENT_URL)
    rerun = _subsection(record, "パッチの後の SC4-2 の打ち直し")
    assert _record_field(rerun, "日付") == "2026-12-20"
    assert _record_field(rerun, "確かめたコミット") == "8230e7a"
    assert _record_field(rerun, "合否") == "合"
    assert _record_field(rerun, "備考")
    removal = _subsection(record, "外す手順を行った結果")
    assert "一覧が元に戻った" in _record_field(removal, "結果")
    assert "未（PR は ship の後に作る）" not in _doc()


def _flat(text: str) -> str:
    """改行とその後の字下げを除いた文（文書の折り返しをまたいで語を探す）。"""
    return re.sub(r"\n[ \t]*", "", text)


def test_m031_rows_registration():
    """SC4・E11: 単語登録の行。候補の上の1行に「読み 登録 」、今打っている区切りだけの下線とカーソル、Enter で確定し次の
    第1候補、Esc・Ctrl-G で登録の前の表示に戻る。"""
    rows = _table_rows()
    rg1, rg2 = rows["M031-RG-1"], rows["M031-RG-2"]
    for word in ["Sekka", "Ctrl-J", "Ctrl-R", "`Ishi`", "`Ka`", "Enter"]:
        assert word in rg1[1], f"M031-RG-1 の手順に {word!r} が無い"
    for word in ["SC4", "候補の上の1行", "「読み 登録 」", "`せっか 登録 `", "組み立て中の語", "今打っている区切りだけに下線",
                 "語の全体には付かない", "カーソル", "文書に確定し（改行は入らない）", "登録した語がその時の第1候補になり"]:
        assert word in rg1[2], f"M031-RG-1 の期待に {word!r} が無い"
    assert "Ctrl-R" in rg2[1] and "Esc" in rg2[1] and "Ctrl-G" in rg2[1]
    for word in ["SC4", "Esc で登録をやめ", "Ctrl-R の前の表示", "その時の第1候補", "Ctrl-G でも同じ表示に戻り",
                 "文書には何も入らない"]:
        assert word in rg2[2], f"M031-RG-2 の期待に {word!r} が無い"


def test_m031_row_config():
    """SC2: 設定の行。置き場所と JSON、次のフォーカスから効く、Ctrl+Space で変換し Ctrl-J では変換しない。"""
    cf = _table_rows()["M031-CF-1"]
    for word in ["mkdir -p ~/.config/ibus-sekka", "~/.config/ibus-sekka/config.json",
                 '`{"TriggerKey": ["Control+space"], "SandS": true}`', "Super+Space", "ほかの窓", "Ctrl+Space", "Ctrl-J"]:
        assert word in cf[1], f"M031-CF-1 の手順に {word!r} が無い"
    for word in ["SC2", "$HOME/.config/ibus-sekka/config.json", "次のフォーカス", "保存しただけでは",
                 "Ctrl+Space でプリエディットがその時の第1候補", "Ctrl-J では変換せず", "知らせ"]:
        assert word in cf[2], f"M031-CF-1 の期待に {word!r} が無い"


def test_m031_rows_sands():
    """SC4・E1: SandS の行。Space を押したままの英字は大文字で離しても空白なし、単打で空白がちょうど1つ、往復は否。"""
    rows = _table_rows()
    ss1, ss2 = rows["M031-SS-1"], rows["M031-SS-2"]
    assert "Space を押したまま `k`" in ss1[1] and "Space を離す" in ss1[1] and "Ctrl+Space" in ss1[1]
    for word in ["SC4", "大文字の `K`", "Space を離しても空白は入らない", "`Kanji`", "その時の第1候補"]:
        assert word in ss1[2], f"M031-SS-1 の期待に {word!r} が無い"
    assert "単打" in ss2[1]
    for word in ["SC4", "単打のたびに空白がちょうど1つ", "止まらずに続けて打てる", "往復", "否"]:
        assert word in ss2[2], f"M031-SS-2 の期待に {word!r} が無い"


def test_m031_row_notification():
    """SC3: 通知の行。無いパスと ibus restart、通知が1回、最初の打鍵で1行、止まらない、繰り返さない、元に戻す。"""
    nt = _table_rows()["M031-NT-1"]
    for word in ['"DictionaryPath": "/nonexistent/master-dict.db"', "`ibus restart`", "`Kanji`", "`Nihongo`",
                 "ほかの窓", "消して"]:
        assert word in nt[1], f"M031-NT-1 の手順に {word!r} が無い"
    for word in ["SC3", "GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回", "最初の打鍵で候補の上の1行に",
                 "`Sekka: マスター辞書が見つかりません`", "打鍵は止まらず", "繰り返さない", "打った文字は入らない",
                 "元に戻して `ibus restart`", "日本語"]:
        assert word in nt[2], f"M031-NT-1 の期待に {word!r} が無い"


def test_m031_notes():
    """確認の表の前に M031 の注（学習・英字の打ち方・効く時期・変換キー・往復・知らせ）がある。"""
    section = _section("確認の表")
    before_table = _flat(section[: section.find("| id ")])
    for word in ["M031 の注", "第1候補", "Super+Space で入力ソースを英語（US）", "次にフォーカスしたとき",
                 "`ibus restart` の後に効く", "変換キーが Ctrl+Space", "往復", "1回だけ"]:
        assert word in before_table, f"確認の表の前の M031 の注に {word!r} が無い"


def test_m031_record_fields():
    """M031 の記録の項目が Interface contract のとおり1行ずつあり、作者の返答の形の fenced code block が6行の
    `id: 合否 / 備考` と記録の項目を持つ（値の空・非空は見ない）。記録は PR のコメントにも、打つ時期も書く。"""
    m031 = _subsection(_section("記録欄"), "M031 の記録")
    head = m031.split("#### 作者の返答の形")[0]
    for label in M031_RECORD_FIELDS:
        _record_field(head, label)
    flat = _flat(head)
    for word in ["final review の", "land した後", "PR のコメント", "wip/m031-ci", "両方"]:
        assert word in flat, f"M031 の記録の説明に {word!r} が無い"
    m = re.search(r"^#### 作者の返答の形$(.*)", m031, re.M | re.S)
    assert m, "M031 の記録に「#### 作者の返答の形」が無い"
    fence = re.search(r"^```text\n(.*?)^```$", m.group(1), re.M | re.S)
    assert fence, "作者の返答の形に fenced code block が無い"
    lines = fence.group(1).splitlines()
    for row_id in M031_ROW_IDS:
        assert any(re.match(rf"{re.escape(row_id)}: 合否=.* / 備考=", line) for line in lines), \
            f"作者の返答の形に {row_id} の行が無い"
    for label in M031_RECORD_FIELDS:
        assert any(line.startswith(f"{label}:") for line in lines), f"作者の返答の形に「{label}:」が無い"


def test_m031_table_results_recorded():
    """E11: 確認の表の M031 の6行の合否がどれも「合」か「否」で空でない（作者の 2026-12-22 の記録）。"""
    rows = _table_rows()
    for row_id in M031_ROW_IDS:
        assert rows[row_id][3] in ("合", "否"), f"{row_id} の合否が「合」か「否」でない: {rows[row_id][3]!r}"


def test_m031_record_filled():
    """E11・N5: M031 の記録の日付・コミット・nixpkgs の rev・版・PR のコメントの URL・入れる前の2項・外す手順の3項が埋まっている。"""
    m031 = _subsection(_section("記録欄"), "M031 の記録")
    head = m031.split("#### 作者の返答の形")[0]
    assert re.match(r"\d{4}-\d{2}-\d{2}", _record_field(head, "日付")), "日付が YYYY-MM-DD でない"
    assert re.match(r"[0-9a-f]{7,40}", _record_field(head, "確かめたコミット")), "確かめたコミットが SHA でない"
    assert re.search(r"[0-9a-f]{40}", _record_field(head, "`flake.lock` の nixpkgs の rev")), "nixpkgs の rev が無い"
    assert re.search(r"\d+\.\d+", _record_field(head, "仮想環境の ibus の版")), "ibus の版が無い"
    assert re.search(r"\d+\.\d+", _record_field(head, "仮想環境の GNOME（gnome-shell）の版")), "GNOME の版が無い"
    assert re.match(
        r"https://github\.com/YuSabo90002/sekka-workspace/pull/\d+#issuecomment-\d+",
        _record_field(head, "PR のコメントの URL"),
    ), "PR のコメントの URL が無い"
    for label in [
        "入れる前の入力ソース",
        "入れる前のフレームワーク",
        "外す手順: 入力ソースの一覧が元に戻ったか",
        "外す手順: 仮想環境を止めたか",
        "外す手順: ディスクのイメージと out-link を消したか",
    ]:
        assert _record_field(head, label), f"M031 の記録の「{label}」が空"


def test_m031_config_only_inside_vm():
    """N5: 設定ファイルは仮想環境の中の `~/.config/ibus-sekka/` だけで、イメージを消せば消える。"""
    text = _flat(_doc())
    assert "仮想環境の中の `~/.config/ibus-sekka/config.json`" in text
    assert "イメージを消せば消える" in text


def _cmake_value(name: str) -> str:
    m = re.search(rf'set\({name} "([0-9a-f]+)"', FETCH_SKK_JISYO.read_text(encoding="utf-8"))
    assert m, f"FetchSkkJisyo.cmake に {name} が無い"
    return m.group(1)


def test_skkjisyo_pins_match_cmake():
    """公開 flake（ibus-sekka/flake.nix）の SKK-JISYO.L の commit・SHA256 が FetchSkkJisyo.cmake と同じ。"""
    text = PACKAGE_NIX.read_text(encoding="utf-8")
    commits = re.findall(r'skkJisyoCommit = "([0-9a-f]+)"', text)
    hashes = re.findall(r'sha256 = "([0-9a-f]{64})"', text)
    assert commits == [_cmake_value("SEKKA_SKKJISYO_COMMIT")], f"commit {commits} が FetchSkkJisyo.cmake と違う"
    assert hashes == [_cmake_value("SEKKA_SKKJISYO_SHA256")], f"SHA256 {hashes} が FetchSkkJisyo.cmake と違う"


def test_package_is_ibus_engine():
    """公開 flake の package が meta.isIbusEngine = true で、component の exec と icon を置き換え、ビルド時のデータの
    ディレクトリを渡す。手確認用の nix/ibus-sekka-dev.nix は無い。"""
    text = PACKAGE_NIX.read_text(encoding="utf-8")
    assert re.search(r"isIbusEngine\s*=\s*true;", text)
    assert "share/ibus/component/sekka.xml" in text
    assert "@ENGINE_EXEC@" in text and "libexec/ibus-engine-sekka" in text
    assert "@ENGINE_ICON@" in text and "share/ibus-sekka/icons/ibus-sekka.svg" in text
    assert not OLD_PACKAGE_NIX.exists(), "nix/ibus-sekka-dev.nix が残っている"
    assert "IBUS_SEKKA_DATADIR" in text
    assert "share/ibus-sekka/master-dict.db" in text


def test_vm_module():
    """仮想環境の設定が GNOME・GDM・IBus の engines・hostName sekka-ibus・一般ユーザー・メモリ 4096 を持つ。"""
    text = VM_NIX.read_text(encoding="utf-8")
    assert "services.displayManager.gdm.enable = true;" in text
    assert "services.desktopManager.gnome.enable = true;" in text
    assert "{ pkgs, ibusSekka, ... }:" in text
    assert re.search(r"ibus\.engines\s*=\s*\[\s*ibusSekka\s*\]", text)
    assert 'networking.hostName = "sekka-ibus";' in text
    assert "isNormalUser = true;" in text
    assert "memorySize = 4096;" in text


def test_root_flake_outputs():
    """ルートの flake.nix が入力 ibus-sekka（公開 flake）と nixosConfigurations の ibus-sekka-manual-check・
    ibus-sekka-engines-check を持ち、packages.ibus-sekka-dev を持たず、dev shell に qemu を入れない。"""
    text = ROOT_FLAKE.read_text(encoding="utf-8")
    assert 'ibus-sekka.url = "path:./ibus-sekka";' in text
    assert "ibus-sekka.packages.${system}.default" in text
    assert re.search(r"nixosConfigurations\.ibus-sekka-manual-check\s*=", text)
    assert re.search(r"nixosConfigurations\.ibus-sekka-engines-check\s*=", text)
    assert "ibus-sekka-dev" not in text
    assert "./nix/ibus-sekka-manual-check-vm.nix" in text
    assert "./nix/ibus-sekka-engines-check.nix" in text
    assert "qemu" not in text, "ルートの flake.nix に qemu がある（dev shell に入れない）"


def test_preparation_names_public_flake_package():
    """M032 SC4: 準備 1 のエンジンの package は公開 flake（ibus-sekka/flake.nix）のもので、準備 5 の例のパスは
    ibus-sekka-0.1.0。準備に ibus-sekka-dev・nix/ibus-sekka-dev.nix の案内が残らない。"""
    prep = _section("準備")
    assert "ibus-sekka/flake.nix" in prep
    assert "/nix/store/...-ibus-sekka-0.1.0/share/ibus-sekka/master-dict.db" in prep
    assert "ibus-sekka-dev" not in prep
    assert "nix/ibus-sekka-dev.nix" not in prep


# --- M032 SC3（E6・N4）: Ubuntu 26.04 の仮想環境でリリースの deb を入れて全行を打つ節 ---

M032_SECTION = "M032 の確かめ（Ubuntu 26.04 とリリースの deb）"
M032_SUBSECTIONS = [
    "Ubuntu 26.04 の仮想環境を用意する（ホスト）",
    "ホストとの受け渡し（共有フォルダ）",
    "入れる前の設定（M032）",
    "リリースの deb を入れる（仮想環境）",
    "確認の表（M032）",
    "外す手順（M032）",
]
M032_ROW_IDS = ["M032-PK-1", "M032-PK-2", "M032-IC-1"] + [f"M032-{i}" for i in ALL_ROW_IDS]
M032_RECORD_FIELDS = [
    "日付",
    "Ubuntu の版（/etc/os-release の PRETTY_NAME）",
    "IBus の版（ibus version）",
    "GNOME の版（gnome-shell --version）",
    "リリースの URL",
    "deb のファイル名",
    "deb の SHA256SUMS の確かめ（sha256sum -c の結果）",
    "マスター辞書のパス（/proc の maps）",
    "PR のコメントの URL",
    "入れる前の入力ソース",
    "入れる前のフレームワーク",
    "外す手順: 入力ソースの一覧が元に戻ったか",
    "外す手順: パッケージを外したか",
    "外す手順: 仮想環境を止めたか",
    "外す手順: ディスクのイメージと ISO と共有フォルダを消したか",
    "気づいたこと",
]
DEB_NAME = "ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb"
RELEASE_URL = "https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0"


def _m032_sub(title: str) -> str:
    """M032 の節の `### <title>` から次の `### ` の見出しまで。"""
    m = re.search(rf"^### {re.escape(title)}$(.*?)(?=^### |\Z)", _section(M032_SECTION), re.M | re.S)
    assert m, f"M032 の節に「### {title}」が無い"
    return m.group(1)


def _m032_rows() -> list[list[str]]:
    return [
        _cells(line)
        for line in _m032_sub("確認の表（M032）").splitlines()
        if line.startswith("|") and _cells(line)[0].startswith("M032-")
    ]


def test_m032_section_between_uninstall_and_record():
    """M032 の節が「外す手順」の後・「記録欄」の前にあり、6つの小節をこの順で持つ。"""
    text = _doc()
    starts = [re.search(rf"^## {re.escape(n)}$", text, re.M) for n in ["外す手順", M032_SECTION, "記録欄"]]
    assert all(starts), "外す手順・M032 の節・記録欄のどれかが無い"
    assert starts[0].start() < starts[1].start() < starts[2].start(), "M032 の節が外す手順と記録欄の間に無い"
    section = _section(M032_SECTION)
    positions = []
    for title in M032_SUBSECTIONS:
        m = re.search(rf"^### {re.escape(title)}$", section, re.M)
        assert m, f"M032 の節に「### {title}」が無い"
        positions.append(m.start())
    assert positions == sorted(positions), f"M032 の小節の順が {M032_SUBSECTIONS} と違う"


def test_m032_vm_outside_repo_with_iso_check():
    """N4: 仮想環境の用意はリポジトリの外の ~/.cache/sekka-ubuntu-vm で、ISO を公式の SHA256SUMS で確かめ、
    qcow2 のイメージと QEMU（KVM、4096 MB）の起動のコマンドを fenced code block に持つ。実デスクトップに入れない。"""
    prep = _m032_sub("Ubuntu 26.04 の仮想環境を用意する（ホスト）")
    for word in ['VM="$HOME/.cache/sekka-ubuntu-vm"', "https://releases.ubuntu.com/", "SHA256SUMS",
                 "sha256sum -c --ignore-missing SHA256SUMS", "qemu-img create -f qcow2", "nix shell nixpkgs#qemu_kvm",
                 "-enable-kvm", "-m 4096", "desktop-amd64.iso"]:
        assert word in prep, f"仮想環境の用意に {word!r} が無い"
    assert re.search(r"^\s*```sh\n(?:(?!```).)*qemu-system-x86_64(?:(?!```).)*```", prep, re.M | re.S), \
        "起動のコマンドが fenced code block に無い"
    intro = _flat(_section(M032_SECTION).split("### ")[0])
    assert "作者の実デスクトップに deb を入れない" in intro
    assert "実デスクトップの入力メソッドの設定も変えない" in intro
    assert "リポジトリの外の `~/.cache/sekka-ubuntu-vm/`" in intro


def test_m032_shared_folder():
    """LESSONS 031: ホストとの受け渡しはリポジトリの外の共有フォルダ（QEMU の 9p）で、リポジトリに何も書かない。"""
    shared = _m032_sub("ホストとの受け渡し（共有フォルダ）")
    assert "~/.cache/sekka-ubuntu-vm/shared" in shared
    assert "sudo mount -t 9p -o trans=virtio sekka-shared /mnt/shared" in shared
    assert "リポジトリにも、ホストの入力メソッドの設定にも" in _flat(shared)
    prep = _m032_sub("Ubuntu 26.04 の仮想環境を用意する（ホスト）")
    assert "-virtfs local,path=" in prep and "mount_tag=sekka-shared,security_model=none" in prep


def test_m032_prior_settings_and_versions():
    """入れる前の設定（M032）: 入力ソースの一覧・フレームワーク（pgrep）・版（PRETTY_NAME・ibus version・gnome-shell）。"""
    prior = _m032_sub("入れる前の設定（M032）")
    for word in ["入力ソースの一覧", "pgrep -a ibus-daemon", "pgrep -a fcitx5", "PRETTY_NAME", "/etc/os-release",
                 "ibus version", "gnome-shell --version"]:
        assert word in prior, f"入れる前の設定（M032）に {word!r} が無い"


def test_m032_install_release_deb():
    """リリースのページから deb と SHA256SUMS を取り、sha256sum -c の結果の行を書き（ハッシュの値は書かない）、
    apt で入れ、/proc の maps で /usr/share/ibus-sekka/master-dict.db を見る。"""
    inst = _m032_sub("リリースの deb を入れる（仮想環境）")
    for word in [RELEASE_URL, DEB_NAME, "SHA256SUMS", "sha256sum -c --ignore-missing SHA256SUMS",
                 f"sudo apt install ./{DEB_NAME}", f"{DEB_NAME}: OK", "ハッシュの値は書かない",
                 "grep -i dic /proc/$(pgrep -f engine-sekka)/maps", "/usr/share/ibus-sekka/master-dict.db"]:
        assert word in _flat(inst), f"deb の入れ方に {word!r} が無い"


def test_m032_table():
    """C5・E6: M032 の確認の表は5列で、M032-PK-1・PK-2・IC-1 と既存の全行に M032- を付けた行がちょうど同じ順。
    手順と期待は空でなく、合否と備考の列がある（値の空・非空は見ない）。表の前に学習の注がある。"""
    table = _m032_sub("確認の表（M032）")
    headers = [_cells(l) for l in table.splitlines() if l.startswith("| id ")]
    assert headers == [HEADER], f"M032 の確認の表の見出しが {HEADER} でない: {headers}"
    rows = _m032_rows()
    assert [r[0] for r in rows] == M032_ROW_IDS, f"M032 の確認の表の行が違う: {[r[0] for r in rows]}"
    for cells in rows:
        assert len(cells) == len(HEADER), f"{cells[0]} の行が5列でない: {cells}"
        assert cells[1] and cells[2], f"{cells[0]} の行の手順か期待が空"
    note = table.find("学習の注")
    assert 0 <= note < table.find("| id "), "M032 の表の前に学習の注が無い"
    assert "その時の第1候補" in table[:table.find("| id ")]


def test_m032_table_rows_content():
    """SC3: PK-1 は SHA256SUMS の一致、PK-2 は入る先（Interface contract C2）、IC-1 は Sekka が出て足せる
    （アイコンの表示は求めない。INTENT C3、sekka-workspace の #68）。
    既存の行の相当行は既存の id を名指し、SC4-1 はマスター辞書のパス、NT-1 は仮想環境の中の設定ファイルだけ。"""
    rows = {r[0]: r for r in _m032_rows()}
    assert "sha256sum -c" in rows["M032-PK-1"][1] and "OK" in rows["M032-PK-1"][2]
    for path in ["/usr/libexec/ibus-engine-sekka", "/usr/share/ibus/component/sekka.xml",
                 "/usr/share/ibus-sekka/master-dict.db", "/usr/share/ibus-sekka/icons/ibus-sekka.svg",
                 "/usr/share/doc/ibus-sekka/LICENSE", "/usr/share/doc/ibus-sekka/DICTIONARY"]:
        assert path in rows["M032-PK-2"][1], f"M032-PK-2 の手順に {path!r} が無い"
    assert "sudo apt install" in rows["M032-PK-2"][1]
    assert "アイコン付き" not in rows["M032-IC-1"][2], "M032-IC-1 の期待がアイコンの表示を求めている"
    assert "Sekka" in rows["M032-IC-1"][2] and "#68" in rows["M032-IC-1"][2]
    assert "入力ソース" in rows["M032-IC-1"][1]
    for row_id in ALL_ROW_IDS:
        cells = rows[f"M032-{row_id}"]
        assert f"`{row_id}`" in cells[1] + cells[2], f"M032-{row_id} が既存の行 {row_id} を名指していない"
    assert "/usr/share/ibus-sekka/master-dict.db" in rows["M032-SC4-1"][2]
    assert "仮想環境の中の `~/.config/ibus-sekka/config.json` だけ" in rows["M032-M031-NT-1"][1]
    assert "`ibus restart`" in rows["M032-M031-NT-1"][1]


def test_m032_uninstall_four_steps():
    """N4: 外す手順（M032）は、入力ソースから外す・apt remove・仮想環境を止める・ホストの作業の場所を消すの4項。"""
    steps = _m032_sub("外す手順（M032）")
    numbered = re.findall(r"^(\d+)\. ", steps, re.M)
    assert numbered == ["1", "2", "3", "4"], f"外す手順（M032）が4項でない: {numbered}"
    for word in ["Sekka を外す", "sudo apt remove ibus-sekka", "poweroff", 'rm -rf "$HOME/.cache/sekka-ubuntu-vm"']:
        assert word in steps, f"外す手順（M032）に {word!r} が無い"


def test_m032_no_host_settings_or_repo_writes():
    """N4: M032 の節はホストの入力メソッドの設定に触れず、作業の場所はリポジトリの外だけ。"""
    section = _section(M032_SECTION)
    for banned in ["dconf", "gsettings", "--replace", ".config/fcitx5", "dbus-run-session", "im-config"]:
        assert banned not in section, f"M032 の節に {banned!r} がある"
    assert not re.search(r"\.config/ibus(?!-sekka\b)", section)
    # 作業の場所（-drive・-virtfs・qemu-img）はどれも ~/.cache/sekka-ubuntu-vm の下
    for path in re.findall(r'(?:file=|path=|qcow2 )"([^"]+)"', section):
        assert path.startswith(("$VM", "$HOME/.cache/sekka-ubuntu-vm")), f"作業の場所がリポジトリの外でない: {path}"


def test_m032_record_fields_and_reply_form():
    """C5: 記録欄の `### M032 の記録` が項目を1行ずつ持ち、`#### 作者の返答の形` の fenced code block が M032 の
    全行の `id: 合否= / 備考=` と記録の項目を持つ（値の空・非空は見ない）。SHA-256 の値を書かせない。"""
    m032 = _subsection(_section("記録欄"), "M032 の記録")
    head = m032.split("#### 作者の返答の形")[0]
    for label in M032_RECORD_FIELDS:
        _record_field(head, label)
    flat = _flat(head)
    for word in ["final review の", "PR のコメント", "両方", "ハッシュの値は書かない"]:
        assert word in flat, f"M032 の記録の説明に {word!r} が無い"
    assert not re.search(r"[0-9a-f]{64}", m032), "M032 の記録に SHA-256 の値がある"
    m = re.search(r"^#### 作者の返答の形$(.*)", m032, re.M | re.S)
    assert m, "M032 の記録に「#### 作者の返答の形」が無い"
    fence = re.search(r"^```text\n(.*?)^```$", m.group(1), re.M | re.S)
    assert fence, "作者の返答の形に fenced code block が無い"
    lines = fence.group(1).splitlines()
    for row_id in M032_ROW_IDS:
        assert any(re.match(rf"{re.escape(row_id)}: 合否=.* / 備考=", line) for line in lines), \
            f"作者の返答の形に {row_id} の行が無い"
    for label in M032_RECORD_FIELDS:
        assert any(line.startswith(f"{label}:") for line in lines), f"作者の返答の形に「{label}:」が無い"


def test_m032_table_results_recorded():
    """E6: M032 の確認の表の全行の合否がどれも「合」か「否」で空でない（作者の 2026-12-23 の記録）。"""
    rows = {r[0]: r for r in _m032_rows()}
    for row_id in M032_ROW_IDS:
        assert rows[row_id][3] in ("合", "否"), f"{row_id} の合否が「合」か「否」でない: {rows[row_id][3]!r}"


def test_m032_record_filled():
    """E6・N4: M032 の記録の日付・版・リリースの URL・deb のファイル名・`sha256sum -c` の結果・PR のコメントの URL・
    入れる前の2項・外す手順の4項が埋まっている。"""
    head = _subsection(_section("記録欄"), "M032 の記録").split("#### 作者の返答の形")[0]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", _record_field(head, "日付")), "日付が YYYY-MM-DD でない"
    assert "26.04" in _record_field(head, "Ubuntu の版（/etc/os-release の PRETTY_NAME）"), "Ubuntu の版が 26.04 でない"
    assert re.search(r"\d+\.\d+", _record_field(head, "IBus の版（ibus version）")), "IBus の版が無い"
    assert re.search(r"\d+\.\d+", _record_field(head, "GNOME の版（gnome-shell --version）")), "GNOME の版が無い"
    assert _record_field(head, "リリースの URL") == RELEASE_URL
    assert _record_field(head, "deb のファイル名") == DEB_NAME
    assert "OK" in _record_field(head, "deb の SHA256SUMS の確かめ（sha256sum -c の結果）"), "sha256sum -c の結果が OK でない"
    assert re.match(
        r"https://github\.com/YuSabo90002/sekka-workspace/pull/\d+#issuecomment-\d+",
        _record_field(head, "PR のコメントの URL"),
    ), "PR のコメントの URL が無い"
    for label in M032_RECORD_FIELDS:
        if label.startswith(("入れる前の", "外す手順: ")):
            assert _record_field(head, label), f"M032 の記録の「{label}」が空"
