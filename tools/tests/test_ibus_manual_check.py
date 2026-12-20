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
- `nix/ibus-sekka-dev.nix` の SKK-JISYO.L の commit・SHA256 が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ。
- ルートの `flake.nix` が `ibus-sekka-dev` と `ibus-sekka-manual-check` の2つの出力を持つ。
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANUAL_CHECK = REPO_ROOT / "ibus-sekka" / "docs" / "manual-check.md"
PACKAGE_NIX = REPO_ROOT / "nix" / "ibus-sekka-dev.nix"
VM_NIX = REPO_ROOT / "nix" / "ibus-sekka-manual-check-vm.nix"
ROOT_FLAKE = REPO_ROOT / "flake.nix"
FETCH_SKK_JISYO = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"

SECTIONS = ["準備", "入れる前の設定", "確認の表", "外す手順", "記録欄"]
ROW_IDS = ["E9-1", "SC4-1", "SC4-2", "SC4-3", "SC5-1", "SC5-2", "SC5-3"]
M030_ROW_IDS = ["M030-CW-1", "M030-CW-2", "M030-ED-1", "M030-ED-2", "M030-ED-3", "M030-ED-4", "M030-ED-5"]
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
        if cells and cells[0] in ROW_IDS + M030_ROW_IDS:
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
    """確認の表に E9-1・SC4-1〜3・SC5-1〜3 と M030 の7行が、どれも5列である。"""
    rows = _table_rows()
    expected = ROW_IDS + M030_ROW_IDS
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
    """N4・N1: ホストの IBus・fcitx5 の設定、dconf に触れる手順と、禁じた起動の形が無い。"""
    text = _doc()
    for banned in ["~/.config/ibus", "~/.config/fcitx5", ".config/ibus", ".config/fcitx5",
                   "dconf", "gsettings", "--replace", "dbus-run-session", "nixos-rebuild switch"]:
        assert banned not in text, f"手順書に {banned!r} がある"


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
    """R1: fcitx5 と同時に動かすと後から開いた方は学習しない、知らせは M031、の注がある。"""
    text = _doc()
    m = re.search(r"fcitx5 と IBus を同時に動かす.*?M031", text, re.S)
    assert m, "ユーザー辞書の注（fcitx5 と同時、M031）が無い"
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
    ids = [i for i in ids if i in ROW_IDS + M030_ROW_IDS]
    assert ids == ROW_IDS + M030_ROW_IDS, f"確認の表の行の順が違う: {ids}"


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


def test_m030_notes():
    """Ctrl-R を M031 まで使わない注と、確認の表の前の画面のキーボード（OSK）の注・M030 の表示の注・学習の注。"""
    assert "Ctrl-R（単語登録）は M031 まで使わない" in _doc()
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


def _cmake_value(name: str) -> str:
    m = re.search(rf'set\({name} "([0-9a-f]+)"', FETCH_SKK_JISYO.read_text(encoding="utf-8"))
    assert m, f"FetchSkkJisyo.cmake に {name} が無い"
    return m.group(1)


def test_skkjisyo_pins_match_cmake():
    """nix/ibus-sekka-dev.nix の SKK-JISYO.L の commit・SHA256 が FetchSkkJisyo.cmake と同じ。"""
    text = PACKAGE_NIX.read_text(encoding="utf-8")
    commits = re.findall(r'skkJisyoCommit = "([0-9a-f]+)"', text)
    hashes = re.findall(r'sha256 = "([0-9a-f]{64})"', text)
    assert commits == [_cmake_value("SEKKA_SKKJISYO_COMMIT")], f"commit {commits} が FetchSkkJisyo.cmake と違う"
    assert hashes == [_cmake_value("SEKKA_SKKJISYO_SHA256")], f"SHA256 {hashes} が FetchSkkJisyo.cmake と違う"


def test_package_is_ibus_engine():
    """package が meta.isIbusEngine = true で、component の exec を置き換え、ビルド時のデータのディレクトリを渡す。"""
    text = PACKAGE_NIX.read_text(encoding="utf-8")
    assert re.search(r"isIbusEngine\s*=\s*true;", text)
    assert "share/ibus/component/sekka.xml" in text
    assert "@ENGINE_EXEC@" in text and "libexec/ibus-engine-sekka" in text
    assert "IBUS_SEKKA_DATADIR" in text
    assert "share/ibus-sekka/master-dict.db" in text


def test_vm_module():
    """仮想環境の設定が GNOME・GDM・IBus の engines・hostName sekka-ibus・一般ユーザー・メモリ 4096 を持つ。"""
    text = VM_NIX.read_text(encoding="utf-8")
    assert "services.displayManager.gdm.enable = true;" in text
    assert "services.desktopManager.gnome.enable = true;" in text
    assert re.search(r"ibus\.engines\s*=\s*\[\s*ibusSekkaDev\s*\]", text)
    assert 'networking.hostName = "sekka-ibus";' in text
    assert "isNormalUser = true;" in text
    assert "memorySize = 4096;" in text


def test_root_flake_outputs():
    """ルートの flake.nix が packages の ibus-sekka-dev と nixosConfigurations の ibus-sekka-manual-check を持ち、
    dev shell に qemu を入れない。"""
    text = ROOT_FLAKE.read_text(encoding="utf-8")
    assert re.search(r"packages\.\$\{system\}\.ibus-sekka-dev\s*=", text)
    assert re.search(r"nixosConfigurations\.ibus-sekka-manual-check\s*=", text)
    assert "./nix/ibus-sekka-dev.nix" in text
    assert "./nix/ibus-sekka-manual-check-vm.nix" in text
    assert "qemu" not in text, "ルートの flake.nix に qemu がある（dev shell に入れない）"
