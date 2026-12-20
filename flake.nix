{
  description = "sekka-fcitx5 — 日本語入力変換システムSekkaのfcitx5実装";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    fenix = {
      url = "github:nix-community/fenix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { self, nixpkgs, fenix }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      fenixPkgs = fenix.packages.${system};

      # The Rust version and components live in ./rust-toolchain.toml, shared with CI.
      rustToolchain = fenixPkgs.fromToolchainFile {
        file = ./rust-toolchain.toml;
        sha256 = "sha256-W3A3rtdDaQW5yOvFr5JVTfngRUCKKUqPCPIW/3aH0nM=";
      };

      # 手確認用の ibus-sekka（手元の木から、dev shell と同じ Rust で作る）。式は nix/ にある。
      rustPlatform = pkgs.makeRustPlatform {
        cargo = rustToolchain;
        rustc = rustToolchain;
      };
      ibus-sekka-dev = pkgs.callPackage ./nix/ibus-sekka-dev.nix {
        inherit rustPlatform;
        root = ./.;
      };
    in
    {
      # モノレポの手確認専用。公開の ibus-sekka の flake・deb・rpm は M032。
      packages.${system}.ibus-sekka-dev = ibus-sekka-dev;

      # GNOME と IBus の NixOS の仮想環境（ibus-sekka/docs/manual-check.md の「準備」）。
      nixosConfigurations.ibus-sekka-manual-check = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { ibusSekkaDev = ibus-sekka-dev; };
        modules = [ ./nix/ibus-sekka-manual-check-vm.nix ];
      };

      devShells.${system}.default = pkgs.mkShell {
        name = "sekka-fcitx5-dev";

        nativeBuildInputs = with pkgs; [
          # Rust（rust-toolchain.toml の stable を fenix で）
          rustToolchain
          cargo-c
          rust-cbindgen
          pkg-config

          # C++
          cmake
          extra-cmake-modules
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
}
