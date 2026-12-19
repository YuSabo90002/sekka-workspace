# ibus-sekka の開発用 package（モノレポの手確認専用。公開の flake・deb・rpm は M032）。
#
# 手元の木（libsekka/・ibus-sekka/・ルートの .cargo/config.toml）から作る。ibus-sekka の
# Cargo.toml は公開タグの libsekka に git で依存し、ルートの .cargo/config.toml の [patch] が
# それを手元の libsekka/ に差し替える。Cargo.lock の sekka は path の項（source が無い）なので、
# Nix の vendoring は sekka を取りに行かず、ビルドは [patch] のまま通る。
#
# 出力:
#   libexec/ibus-engine-sekka            エンジンの実行ファイル
#   share/ibus/component/sekka.xml       exec が libexec/ibus-engine-sekka --ibus の component
#                                        （雛形の exec の要素の @ENGINE_EXEC@ だけを置き換える）
#   share/ibus-sekka/master-dict.db      SKK-JISYO.L から作ったマスター辞書
#   share/doc/ibus-sekka/DICTIONARY      辞書の出典とライセンス
{ lib
, rustPlatform
, fetchurl
, writeText
, root
}:

let
  ibusCargoToml = lib.importTOML (root + "/ibus-sekka/Cargo.toml");

  # libsekka のビルドに要るもの（マニフェストが宣言する bin・bench・example を含む）。
  libsekkaFiles = lib.fileset.unions [
    (root + "/libsekka/Cargo.toml")
    (root + "/libsekka/Cargo.lock")
    (root + "/libsekka/src")
    (root + "/libsekka/bin")
    (root + "/libsekka/benches")
    (root + "/libsekka/examples")
  ];

  src = lib.fileset.toSource {
    inherit root;
    fileset = lib.fileset.unions [
      libsekkaFiles
      (root + "/.cargo/config.toml")
      (root + "/ibus-sekka/Cargo.toml")
      (root + "/ibus-sekka/Cargo.lock")
      (root + "/ibus-sekka/src")
      (root + "/ibus-sekka/data")
      (root + "/ibus-sekka/LICENSE")
    ];
  };

  # SKK-JISYO.L（skk-dev/dict）。commit と SHA256 は fcitx5-sekka/cmake/FetchSkkJisyo.cmake の
  # SEKKA_SKKJISYO_COMMIT・SEKKA_SKKJISYO_SHA256 と同じ値（tools/tests/test_ibus_manual_check.py が
  # 一致を確かめる）。
  skkJisyoCommit = "14a1df7ec8f84410f5fb006978cf00878768150a";
  skkJisyoL = fetchurl {
    name = "SKK-JISYO.L";
    url = "https://raw.githubusercontent.com/skk-dev/dict/${skkJisyoCommit}/SKK-JISYO.L";
    sha256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40";
  };

  # 手元の libsekka/ から作る sekka-dict-tool（ビルド時にマスター辞書を作るためだけに使う）。
  sekkaDictTool = rustPlatform.buildRustPackage {
    pname = "sekka-dict-tool-dev";
    version = (lib.importTOML (root + "/libsekka/Cargo.toml")).package.version;
    src = lib.fileset.toSource {
      inherit root;
      fileset = libsekkaFiles;
    };
    cargoRoot = "libsekka";
    buildAndTestSubdir = "libsekka";
    cargoLock.lockFile = root + "/libsekka/Cargo.lock";
    cargoBuildFlags = [ "--bin" "sekka-dict-tool" ];
    doCheck = false;
  };

  dictionaryNotice = writeText "DICTIONARY" ''
    Master dictionary of ibus-sekka (development build)
    ===================================================

    share/ibus-sekka/master-dict.db is generated at build time from
    SKK-JISYO.L of the SKK dictionary project:

      Source:  https://github.com/skk-dev/dict
      File:    SKK-JISYO.L
      Commit:  ${skkJisyoCommit}
      URL:     ${skkJisyoL.url}

    SKK-JISYO.L is distributed under the GNU General Public License,
    version 2 or (at your option) any later version (GPL-2.0-or-later).
    The generated master-dict.db is a work derived from it and is
    distributed under the same terms. The full source of the dictionary is
    available at the commit above.

    ibus-sekka itself is licensed under GPL-3.0-or-later.
  '';
in
rustPlatform.buildRustPackage {
  pname = "ibus-sekka-dev";
  version = ibusCargoToml.package.version;

  inherit src;

  cargoRoot = "ibus-sekka";
  buildAndTestSubdir = "ibus-sekka";
  cargoLock.lockFile = root + "/ibus-sekka/Cargo.lock";

  # 辞書の探し方の最後（ビルド時のデータのディレクトリ、ibus-sekka/src/dict_path.rs）。
  env.IBUS_SEKKA_DATADIR = "${placeholder "out"}/share";

  # 単体テストは ibus-sekka の CI（cargo test）が持つ。
  doCheck = false;

  postInstall = ''
    mkdir -p $out/libexec
    mv $out/bin/ibus-engine-sekka $out/libexec/ibus-engine-sekka
    rmdir $out/bin

    install -Dm444 ibus-sekka/data/sekka.xml.in $out/share/ibus/component/sekka.xml
    substituteInPlace $out/share/ibus/component/sekka.xml \
      --replace-fail '<exec>@ENGINE_EXEC@ --ibus</exec>' \
        "<exec>$out/libexec/ibus-engine-sekka --ibus</exec>"

    mkdir -p $out/share/ibus-sekka
    ${sekkaDictTool}/bin/sekka-dict-tool convert ${skkJisyoL} \
      --output $out/share/ibus-sekka/master-dict.db
    chmod 444 $out/share/ibus-sekka/master-dict.db

    install -Dm444 ${dictionaryNotice} $out/share/doc/ibus-sekka/DICTIONARY
    install -Dm444 ibus-sekka/LICENSE $out/share/doc/ibus-sekka/LICENSE
  '';

  passthru = { inherit sekkaDictTool skkJisyoL; };

  meta = {
    description = "IBus engine of Sekka, a modeless romaji-to-kana-kanji input method (development build for manual checks)";
    longDescription = ''
      Built from the local sekka-workspace tree for the manual check in a
      NixOS VM. The package includes a master dictionary generated from
      SKK-JISYO.L of https://github.com/skk-dev/dict (commit
      ${skkJisyoCommit}), which is licensed under GPL-2.0-or-later; see
      share/doc/ibus-sekka/DICTIONARY. The engine itself is licensed under
      GPL-3.0-or-later.
    '';
    license = [
      lib.licenses.gpl3Plus
      lib.licenses.gpl2Plus
    ];
    isIbusEngine = true;
    platforms = lib.platforms.linux;
  };
}
