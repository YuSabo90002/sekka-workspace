"""公開 ibus-sekka の flake（ibus-sekka/flake.nix）と、ルートの NixOS の構成・ルート CI の nix ジョブの形を静的に確かめる（M032 SC4・E9・N8）。

ルート CI の tools-tests は Nix を持たないので、nix を呼ばずにファイルの中身と
`ibus-sekka/bin/check_libsekka_tag.sh` の終了コードだけを見る。
- E9（held-out）: ルート CI の nix ジョブは `git archive HEAD ibus-sekka libsekka` でサブツリーだけの木を作り、そこで
  `nix build "path:$tree/ibus-sekka"` で公開 flake を作り、`ibus-sekka-engines-check` の toplevel を
  `--override-input ibus-sekka "path:$tree/ibus-sekka"` で作る。
  libsekka はその木のもの（モノレポの libsekka/）を差す。`ibus-sekka/Cargo.lock` の sekka の版は手元の
  libsekka/ の版なので、版上げからその版の公開までの間は、公開のタグでは作れないため。公開のタグで作る
  確かめは、公開 ibus-sekka の nix.yml がする。
- 公開 flake の入力のタグは Cargo.toml の sekka の依存のタグと同じで、nixpkgs は `libsekka/nixpkgs` に follows する。
  `bin/check_libsekka_tag.sh` は実ツリーで 0、Cargo.toml・flake.nix・flake.lock のどれか1つだけ違うと 1。
- N8: 出力は packages（default と ibus-sekka）だけで、nixosModules・overlay を持たない。`meta.isIbusEngine = true`。
- 公開 flake はサブツリーの外（`../`・ルートの `.cargo/config.toml`）を読まない。
- SKK-JISYO.L の固定が `ibus-sekka/packaging/build-packages.sh` と同じ。
- `nix/ibus-sekka-engines-check.nix` は engines に入力のパッケージを足すコンテナの構成。
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
IBUS_SEKKA = REPO_ROOT / "ibus-sekka"
FLAKE_NIX = IBUS_SEKKA / "flake.nix"
FLAKE_LOCK = IBUS_SEKKA / "flake.lock"
CARGO_TOML = IBUS_SEKKA / "Cargo.toml"
BUILD_PACKAGES = IBUS_SEKKA / "packaging" / "build-packages.sh"
ENGINES_CHECK = REPO_ROOT / "nix" / "ibus-sekka-engines-check.nix"
ROOT_FLAKE = REPO_ROOT / "flake.nix"
ROOT_CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
CHECK_SCRIPT = Path("bin") / "check_libsekka_tag.sh"

# 検査スクリプトが読むファイルだけを tmp に写す。
_COPIED = ["Cargo.toml", "flake.nix", "flake.lock", "bin/check_libsekka_tag.sh"]


def _flake_text() -> str:
    return FLAKE_NIX.read_text(encoding="utf-8")


def _cargo_tag() -> str:
    m = re.search(
        r'^sekka = \{ git = "https://github\.com/YuSabo90002/libsekka", tag = "(v[0-9]+\.[0-9]+\.[0-9]+)" \}$',
        CARGO_TOML.read_text(encoding="utf-8"),
        re.M,
    )
    assert m, "ibus-sekka/Cargo.toml に公開 libsekka のタグの依存の行が無い"
    return m.group(1)


def _run_check(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(CHECK_SCRIPT)], cwd=root, capture_output=True, text=True, check=False
    )


def _copy_tree(tmp_path: Path) -> Path:
    dst = tmp_path / "ibus-sekka"
    for rel in _COPIED:
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(IBUS_SEKKA / rel, dst / rel)
    return dst


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path.name} に {old!r} が無い"
    path.write_text(text.replace(old, new), encoding="utf-8")


def _nix_ibus_job_runs() -> str:
    ci = yaml.safe_load(ROOT_CI.read_text(encoding="utf-8"))
    steps = ci["jobs"]["nix-ibus"]["steps"]
    runs = [" ".join(s.get("run", "").split()) for s in steps]
    # 行の継ぎ（` \`）を外して1行として読む。
    return "\n".join(runs).replace(" \\ ", " ")


# --- 公開 flake ------------------------------------------------------------------------


def test_flake_input_tag_matches_cargo_toml():
    """入力 libsekka は公開 libsekka の Cargo.toml と同じタグで、nixpkgs と fenix は libsekka のものに follows する。"""
    text = _flake_text()
    assert f'    libsekka.url = "github:YuSabo90002/libsekka/{_cargo_tag()}";' in text
    assert 'nixpkgs.follows = "libsekka/nixpkgs";' in text
    assert "nixpkgs.url" not in text
    assert 'fenix.follows = "libsekka/fenix";' in text
    assert "fenix.url" not in text
    assert re.search(r"outputs = \{ self, nixpkgs, libsekka, fenix \}:", text), "入力は libsekka・nixpkgs・fenix だけ"


def test_flake_builds_with_the_pinned_toolchain():
    """Rust は nixpkgs のものでなく fenix の固定した版で、channel は rust-toolchain.toml から読み、sha256 は libsekka の flake と同じ。"""
    text = _flake_text()
    assert "channel = (lib.importTOML ./rust-toolchain.toml).toolchain.channel;" in text
    assert "pkgs.rustPlatform" not in text
    assert "ibus-sekka = rustPlatform.buildRustPackage {" in text
    # channel だけ上げて sha256 を残すと、古い版が store から使われうるので、両方の flake で揃える。
    pin = r'sha256 = "(sha256-[^"]+)";'
    libsekka = (REPO_ROOT / "libsekka" / "flake.nix").read_text(encoding="utf-8")
    assert re.findall(pin, text) == re.findall(pin, libsekka)
    assert len(re.findall(pin, text)) == 1


def test_flake_lock_pins_the_same_tag():
    """flake.lock があり、libsekka の original.ref が Cargo.toml のタグと同じ。"""
    lock = json.loads(FLAKE_LOCK.read_text(encoding="utf-8"))
    name = lock["nodes"][lock["root"]]["inputs"]["libsekka"]
    node = lock["nodes"][name]
    assert node["original"] == {
        "owner": "YuSabo90002", "ref": _cargo_tag(), "repo": "libsekka", "type": "github",
    }


def test_flake_outputs_are_packages_only():
    """N8: 出力は packages の default と ibus-sekka（同じもの）だけ。モジュール・overlay・設定の書き換えを持たない。"""
    text = _flake_text()
    assert re.search(r"packages\.\$\{system\} = \{\s*inherit ibus-sekka;\s*default = ibus-sekka;\s*\};", text)
    for forbidden in ["nixosModules", "overlay", "nixosConfigurations", "homeManagerModules", "services."]:
        assert forbidden not in text, forbidden


def test_flake_package_shape():
    """pname ibus-sekka・版は Cargo.toml から・meta.isIbusEngine・公開 URL・2つのライセンス・入る先の各パス。"""
    text = _flake_text()
    assert 'pname = "ibus-sekka";' in text
    assert "version = cargoToml.package.version;" in text
    assert "lib.importTOML ./Cargo.toml" in text
    assert re.search(r"isIbusEngine\s*=\s*true;", text)
    assert 'homepage = "https://github.com/YuSabo90002/ibus-sekka";' in text
    assert "lib.licenses.gpl3Plus" in text and "lib.licenses.gpl2Plus" in text
    for needle in [
        "$out/libexec/ibus-engine-sekka",
        "$out/share/ibus/component/sekka.xml",
        "$out/share/ibus-sekka/master-dict.db",
        "chmod 444 $out/share/ibus-sekka/master-dict.db",
        "$out/share/ibus-sekka/icons/ibus-sekka.svg",
        "$out/share/doc/ibus-sekka/LICENSE",
        "$out/share/doc/ibus-sekka/DICTIONARY",
        "'<exec>@ENGINE_EXEC@ --ibus</exec>'",
        "'<icon>@ENGINE_ICON@</icon>'",
        'env.IBUS_SEKKA_DATADIR = "${placeholder "out"}/share";',
        "${libsekkaPkg}/bin/sekka-dict-tool convert ${skkJisyoL}",
    ]:
        assert needle in text, needle


def test_flake_patches_sekka_to_the_input():
    """sekka の git 依存は、入力 libsekka の源の木への [patch] をビルドの中で書いて差し込む（outputHashes に頼らない）。"""
    text = _flake_text()
    assert '[patch."https://github.com/YuSabo90002/libsekka"]' in text
    assert 'sekka = { path = "${libsekka}" }' in text
    assert "cargoLock.lockFile = ./Cargo.lock;" in text
    assert "outputHashes" not in text


def test_flake_does_not_leave_subtree():
    """公開 flake はサブツリーの外（`../`・ルートの `.cargo/config.toml`）を読まない。"""
    text = _flake_text()
    assert "../" not in text
    assert ".cargo" not in text


def test_dictionary_pin_matches_build_packages():
    """SKK-JISYO.L の commit・SHA256 が packaging/build-packages.sh と同じ。"""
    sh = BUILD_PACKAGES.read_text(encoding="utf-8")
    commit = re.search(r'^SKKJISYO_COMMIT="([0-9a-f]{40})"$', sh, re.M).group(1)
    sha256 = re.search(r'^SKKJISYO_SHA256="([0-9a-f]{64})"$', sh, re.M).group(1)
    text = _flake_text()
    assert re.findall(r'skkJisyoCommit = "([0-9a-f]+)";', text) == [commit]
    assert re.findall(r'sha256 = "([0-9a-f]+)";', text) == [sha256]
    assert "raw.githubusercontent.com/skk-dev/dict/${skkJisyoCommit}/SKK-JISYO.L" in text


# --- bin/check_libsekka_tag.sh ---------------------------------------------------------


def test_check_passes_on_real_tree():
    """実ツリーでは Cargo.toml・flake.nix・flake.lock のタグが同じで、検査が exit 0。"""
    result = _run_check(IBUS_SEKKA)
    assert result.returncode == 0, result.stderr


def test_check_fails_when_only_cargo_tag_changes(tmp_path):
    """Cargo.toml のタグだけを変えると exit 1。"""
    root = _copy_tree(tmp_path)
    _replace(root / "Cargo.toml", f'tag = "{_cargo_tag()}"', 'tag = "v99.0.0"')
    result = _run_check(root)
    assert result.returncode == 1
    assert "v99.0.0" in result.stderr


def test_check_fails_when_only_flake_tag_changes(tmp_path):
    """flake.nix の入力のタグだけを変えると exit 1。"""
    root = _copy_tree(tmp_path)
    _replace(root / "flake.nix", f"libsekka/{_cargo_tag()}\"", 'libsekka/v99.0.0"')
    result = _run_check(root)
    assert result.returncode == 1
    assert "v99.0.0" in result.stderr


def test_check_fails_when_only_lock_ref_changes(tmp_path):
    """flake.lock の original.ref だけを変えると exit 1。"""
    root = _copy_tree(tmp_path)
    _replace(root / "flake.lock", f'"ref": "{_cargo_tag()}"', '"ref": "v99.0.0"')
    result = _run_check(root)
    assert result.returncode == 1
    assert "flake.lock" in result.stderr


def test_check_fails_without_lock(tmp_path):
    """flake.lock が無いと exit 1。"""
    root = _copy_tree(tmp_path)
    (root / "flake.lock").unlink()
    result = _run_check(root)
    assert result.returncode == 1
    assert "flake.lock" in result.stderr


# --- ルートの flake と NixOS の構成 -------------------------------------------------------


def test_root_flake_uses_public_flake():
    """ルートの flake は入力 ibus-sekka（path:./ibus-sekka）の default を2つの構成の engines に渡す。"""
    text = ROOT_FLAKE.read_text(encoding="utf-8")
    assert 'ibus-sekka.url = "path:./ibus-sekka";' in text
    assert "ibusSekka = ibus-sekka.packages.${system}.default;" in text
    assert re.search(r"nixosConfigurations\.ibus-sekka-manual-check\s*=", text)
    assert re.search(r"nixosConfigurations\.ibus-sekka-engines-check\s*=", text)
    assert "./nix/ibus-sekka-engines-check.nix" in text
    assert text.count("specialArgs = { inherit ibusSekka; };") == 2
    assert "ibus-sekka-dev" not in text


def test_engines_check_module():
    """CI 用の構成はコンテナで、engines に入力のパッケージを足すだけ。"""
    text = ENGINES_CHECK.read_text(encoding="utf-8")
    assert "{ ibusSekka, ... }:" in text
    assert "boot.isContainer = true;" in text
    assert re.search(r"ibus\.engines\s*=\s*\[\s*ibusSekka\s*\];", text)
    assert 'type = "ibus";' in text
    assert "system.stateVersion" in text


# --- ルート CI の nix ジョブ（E9） ---------------------------------------------------------


def test_e9_root_ci_builds_from_subtree_alone():
    """E9: サブツリーだけの木で公開 flake を作り、その木を差した engines-check の toplevel を作る。"""
    joined = _nix_ibus_job_runs()
    assert "git archive HEAD ibus-sekka libsekka" in joined
    assert '(cd "$tree/ibus-sekka" && sh bin/check_libsekka_tag.sh)' in joined
    assert 'nix build "path:$tree/ibus-sekka" --override-input libsekka "path:$tree/libsekka"' in joined
    assert (
        "nix build .#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel"
        ' --override-input ibus-sekka "path:$tree/ibus-sekka"'
        ' --override-input ibus-sekka/libsekka "path:$tree/libsekka" --no-write-lock-file'
    ) in joined
    assert "nix-store -qR" in joined
    assert (
        "nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath"
        ' --override-input ibus-sekka "path:$tree/ibus-sekka"'
        ' --override-input ibus-sekka/libsekka "path:$tree/libsekka" --no-write-lock-file'
    ) in joined


def test_e9_root_ci_uses_the_archived_libsekka_and_does_not_push():
    """E9: ibus-sekka の段は、作業木でなく木に取り出した libsekka を差し、Cachix へ push しない。"""
    ci = yaml.safe_load(ROOT_CI.read_text(encoding="utf-8"))
    steps = ci["jobs"]["nix-ibus"]["steps"]
    ibus = [s for s in steps if "ibus-sekka" in s.get("run", "")]
    assert len(ibus) == 1
    run = ibus[0]["run"]
    assert "./libsekka" not in run
    assert "cachix" not in run.lower()
