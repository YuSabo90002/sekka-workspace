{
  description = "ibus-sekka — IBus engine for the Sekka modeless Japanese input model";

  inputs = {
    # The tag must equal the tag of the sekka dependency in Cargo.toml;
    # bin/check_libsekka_tag.sh checks this (and flake.lock) in CI.
    libsekka.url = "github:YuSabo90002/libsekka/v0.21.1";
    # Build against the same nixpkgs as libsekka, so sekka-dict-tool comes from
    # the same store path the libsekka flake builds.
    nixpkgs.follows = "libsekka/nixpkgs";
    # The same fenix as libsekka, so both flakes share one Rust toolchain.
    fenix.follows = "libsekka/fenix";
  };

  outputs = { self, nixpkgs, libsekka, fenix }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      lib = pkgs.lib;

      libsekkaPkg = libsekka.packages.${system}.default;

      # Pin the exact Rust release used by the development environment and CI
      # (rust-toolchain.toml). nixpkgs may ship a different release, so fenix
      # provides this one. Update sha256 together with the channel.
      rustToolchain = (fenix.packages.${system}.toolchainOf {
        channel = (lib.importTOML ./rust-toolchain.toml).toolchain.channel;
        sha256 = "sha256-t1CsQqHaN+T3yycrJ5JtzP14MqXFAuxXBqS7nG4fRB8=";
      }).minimalToolchain;

      rustPlatform = pkgs.makeRustPlatform {
        cargo = rustToolchain;
        rustc = rustToolchain;
      };

      # Read the version from Cargo.toml instead of writing it a second time here.
      cargoToml = lib.importTOML ./Cargo.toml;

      # SKK-JISYO.L from skk-dev/dict. The commit and SHA256 are the same values
      # as SKKJISYO_COMMIT and SKKJISYO_SHA256 in packaging/build-packages.sh;
      # the sandbox has no network, so the file is a fixed-output fetch.
      skkJisyoCommit = "14a1df7ec8f84410f5fb006978cf00878768150a";
      skkJisyoL = pkgs.fetchurl {
        name = "SKK-JISYO.L";
        url = "https://raw.githubusercontent.com/skk-dev/dict/${skkJisyoCommit}/SKK-JISYO.L";
        sha256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40";
      };

      ibus-sekka = rustPlatform.buildRustPackage {
        pname = "ibus-sekka";
        version = cargoToml.package.version;

        # Only the files the build reads (never target/ or result).
        src = lib.fileset.toSource {
          root = ./.;
          fileset = lib.fileset.unions [
            ./Cargo.toml
            ./Cargo.lock
            ./src
            ./data
            ./LICENSE
            ./DICTIONARY
          ];
        };

        cargoLock.lockFile = ./Cargo.lock;

        # Cargo.toml depends on libsekka by its git tag. Cargo.lock records
        # sekka without a source (a path entry), so the vendoring above does not
        # fetch it; this patch points the dependency at the source tree of the
        # libsekka input (the same tag), so the build stays offline.
        postPatch = ''
          cat >> Cargo.toml <<'EOF'

          [patch."https://github.com/YuSabo90002/libsekka"]
          sekka = { path = "${libsekka}" }
          EOF
        '';

        # The last place the engine looks for the master dictionary
        # (src/dict_path.rs).
        env.IBUS_SEKKA_DATADIR = "${placeholder "out"}/share";

        # The unit tests run in the CI of this repository (cargo test).
        doCheck = false;

        postInstall = ''
          mkdir -p $out/libexec
          mv $out/bin/ibus-engine-sekka $out/libexec/ibus-engine-sekka
          rmdir $out/bin

          install -Dm444 data/icons/ibus-sekka.svg $out/share/ibus-sekka/icons/ibus-sekka.svg

          install -Dm444 data/sekka.xml.in $out/share/ibus/component/sekka.xml
          substituteInPlace $out/share/ibus/component/sekka.xml \
            --replace-fail '<exec>@ENGINE_EXEC@ --ibus</exec>' \
              "<exec>$out/libexec/ibus-engine-sekka --ibus</exec>" \
            --replace-fail '<icon>@ENGINE_ICON@</icon>' \
              "<icon>$out/share/ibus-sekka/icons/ibus-sekka.svg</icon>"

          mkdir -p $out/share/ibus-sekka
          ${libsekkaPkg}/bin/sekka-dict-tool convert ${skkJisyoL} \
            --output $out/share/ibus-sekka/master-dict.db
          chmod 444 $out/share/ibus-sekka/master-dict.db

          install -Dm444 DICTIONARY $out/share/doc/ibus-sekka/DICTIONARY
          install -Dm444 LICENSE $out/share/doc/ibus-sekka/LICENSE
        '';

        meta = {
          description = "IBus engine for Sekka, a modeless romaji-to-kana-kanji input method (with the SKK-JISYO.L master dictionary)";
          longDescription = ''
            ibus-sekka is an IBus engine built on libsekka. Add it to
            i18n.inputMethod.ibus.engines on NixOS. The package includes a
            master dictionary generated from SKK-JISYO.L of
            https://github.com/skk-dev/dict (commit ${skkJisyoCommit}),
            which is licensed under GPL-2.0-or-later; see
            share/doc/ibus-sekka/DICTIONARY. The engine itself is licensed
            under GPL-3.0-or-later.
          '';
          homepage = "https://github.com/YuSabo90002/ibus-sekka";
          license = [
            lib.licenses.gpl3Plus
            lib.licenses.gpl2Plus
          ];
          isIbusEngine = true;
          platforms = [ system ];
        };
      };
    in
    {
      packages.${system} = {
        inherit ibus-sekka;
        default = ibus-sekka;
      };
    };
}
