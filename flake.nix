{
  description = "sekka-fcitx5 — 日本語入力変換システムSekkaのfcitx5実装";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    fenix = {
      url = "github:nix-community/fenix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    # 公開 ibus-sekka の flake（ibus-sekka/flake.nix）。公開 libsekka のタグを入力で取って作るので、
    # モノレポの libsekka/ には頼らない。ルート CI は、サブツリーだけの木（ibus-sekka と
    # libsekka）を --override-input で差す。
    ibus-sekka.url = "path:./ibus-sekka";
  };

  outputs = { self, nixpkgs, fenix, ibus-sekka }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      fenixPkgs = fenix.packages.${system};

      # The Rust version and components live in ./rust-toolchain.toml, shared with CI.
      rustToolchain = fenixPkgs.fromToolchainFile {
        file = ./rust-toolchain.toml;
        sha256 = "sha256-t1CsQqHaN+T3yycrJ5JtzP14MqXFAuxXBqS7nG4fRB8=";
      };

      # 公開 flake の ibus-sekka のパッケージ（NixOS の利用者が i18n.inputMethod.ibus.engines に足すもの）。
      ibusSekka = ibus-sekka.packages.${system}.default;
    in
    {
      # GNOME と IBus の NixOS の仮想環境（ibus-sekka/docs/manual-check.md の「準備」）。
      nixosConfigurations.ibus-sekka-manual-check = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit ibusSekka; };
        modules = [ ./nix/ibus-sekka-manual-check-vm.nix ];
      };

      # ルート CI の nix-ibus ジョブが toplevel を作る小さな構成（engines に公開 flake のパッケージを足すだけ）。
      nixosConfigurations.ibus-sekka-engines-check = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit ibusSekka; };
        modules = [ ./nix/ibus-sekka-engines-check.nix ];
      };

      devShells.${system} = {
        # ルート CI の nix ジョブが、flake のパッケージの E2E（e2e の -m nixpkg）だけを走らせる小さな環境。
        # Rust の toolchain を取らずに済ませる。ふだんの開発は下の default を使う。
        e2e-nixpkg = pkgs.mkShellNoCC {
          name = "sekka-e2e-nixpkg";
          packages = [
            (pkgs.python3.withPackages (ps: with ps; [ jeepney pytest ]))
            pkgs.dbus
            pkgs.fcitx5
          ];
        };

        default = pkgs.mkShell {
          name = "sekka-fcitx5-dev";

          nativeBuildInputs = with pkgs; [
            # Rust（rust-toolchain.toml の stable を fenix で）
            rustToolchain
            cargo-c
            rust-cbindgen
            pkg-config

            # C++
            cmake
            kdePackages.extra-cmake-modules
            gcc

            # テスト
            gtest

            # E2Eテスト (Python)
            (python3.withPackages (ps: with ps; [ jeepney pytest pytest-xdist pyyaml ]))
            dbus  # dbus-daemon（e2e/conftest.pyの隔離バス起動に必須。WR-01）
            ibus  # ibus-daemon（e2e-ibus の隔離した IBus の E2E に必須）

            # i18n（fcitx5-sekka の po/ 翻訳を msgfmt でビルドする）
            gettext

            # ユーティリティ
            nkf
          ];

          buildInputs = with pkgs; [
            fcitx5
          ];

          shellHook = ''
            # libsekka の開発用インストール先（fcitx5-sekka が pkg-config で参照する）
            export SEKKA_PREFIX="$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.sekka-prefix"
            export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig''${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"

            echo "sekka-fcitx5 開発環境"
            echo "  Rust:   $(rustc --version)"
            echo "  CMake:  $(cmake --version | head -1)"
            echo "  fcitx5: $(pkg-config --modversion Fcitx5Core 2>/dev/null || echo '未検出')"
            echo ""
            echo "ビルド手順:"
            echo "  cd libsekka && cargo cinstall --release --prefix=\"\$SEKKA_PREFIX\" --libdir=lib"
            echo "  cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build"
          '';
        };
      };
    };
}
