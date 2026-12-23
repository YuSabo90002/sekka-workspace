# ibus-sekka の手確認の仮想環境（GNOME と IBus の NixOS）。手順は ibus-sekka/docs/manual-check.md。
#
# リポジトリの根で
#   nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link <リポジトリの外>
# で作り、NIX_DISK_IMAGE をリポジトリの外に向けて <out-link>/bin/run-sekka-ibus-vm で起動する。
# qemu は既定の hostPkgs.qemu_kvm を使う（dev shell には入れない）。ストアはホストから共有し、
# 仮想環境の中の変更はディスクのイメージ（NIX_DISK_IMAGE）にだけ入る。ホストの設定には触れない。
# エンジンは公開 flake（ibus-sekka/flake.nix）のパッケージで、NixOS の利用者と同じ形で engines に足す。
{ pkgs, ibusSekka, ... }:

{
  networking.hostName = "sekka-ibus";

  # GNOME と GDM。GNOME を有効にすると i18n.inputMethod は既定で IBus になる。
  services.displayManager.gdm.enable = true;
  services.desktopManager.gnome.enable = true;

  i18n.inputMethod = {
    enable = true;
    type = "ibus";
    ibus.engines = [ ibusSekka ];
  };

  # 手確認のテキストエディタ（GNOME の「テキストエディター」）。
  environment.systemPackages = [ pkgs.gnome-text-editor ];

  # 仮想環境の中だけのユーザー。パスワードは手順書に書いてある。
  users.users.sekka = {
    isNormalUser = true;
    description = "Sekka manual check";
    initialPassword = "sekka";
    extraGroups = [ "wheel" ];
  };

  virtualisation.vmVariant.virtualisation = {
    memorySize = 4096;
    cores = 2;
  };

  system.stateVersion = "26.05";
}
