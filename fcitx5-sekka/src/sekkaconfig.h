// sekkaconfig.h — Sekka設定定義
// fcitx5の設定フレームワーク（FCITX_CONFIGURATION）を使用
#ifndef SEKKA_CONFIG_H
#define SEKKA_CONFIG_H

#include <fcitx-config/configuration.h>
#include <fcitx-config/enum.h>
#include <fcitx-utils/i18nstring.h>
#include <fcitx-utils/key.h>

namespace fcitx {

/// Sekka入力メソッドの設定項目
FCITX_CONFIGURATION(
    SekkaConfig,
    /// 辞書ファイルのパス
    fcitx::Option<std::string> dictionaryPath{
        this, "DictionaryPath", "辞書パス",
        "/usr/share/fcitx5/sekka/master-dict.db"};
    /// ユーザー辞書のパス
    fcitx::Option<std::string> userDictionaryPath{
        this, "UserDictionaryPath", "ユーザー辞書パス", ""};
    /// 変換トリガーキー（デフォルト: Ctrl+J）
    fcitx::Option<fcitx::KeyList> triggerKey{
        this, "TriggerKey", "変換キー",
        {fcitx::Key("Control+j")}};
    /// あいまい検索の閾値（0〜100、パーセント表現。80 = 0.8）
    fcitx::Option<int> fuzzyThreshold{
        this, "FuzzyThreshold", "あいまい検索閾値", 80};);

} // namespace fcitx

#endif // SEKKA_CONFIG_H
