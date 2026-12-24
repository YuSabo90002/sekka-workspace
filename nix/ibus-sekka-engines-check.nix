# ルート CI の nix-ibus ジョブが作る小さな NixOS の構成（ibus-sekka の公開 flake の確かめ）。
#
# NixOS の利用者と同じ形で、公開 flake のパッケージを i18n.inputMethod.ibus.engines に足すだけ。
# コンテナの構成にして、カーネルやブートローダを閉包に入れない。ルート CI は
#   nix build .#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel \
#     --override-input ibus-sekka "path:$tree/ibus-sekka" \
#     --override-input ibus-sekka/libsekka "path:$tree/libsekka" --no-write-lock-file
# でサブツリーだけの木から作り、閉包に ibus-sekka-<版> が入ることを確かめる。
{ ibusSekka, ... }:

{
  boot.isContainer = true;

  i18n.inputMethod = {
    enable = true;
    type = "ibus";
    ibus.engines = [ ibusSekka ];
  };

  system.stateVersion = "26.05";
}
