// focuspolicy.h — フォーカス喪失時の未コミット文字列の扱いを判定する純粋関数
#ifndef FOCUSPOLICY_H
#define FOCUSPOLICY_H

#include <fcitx/event.h>

namespace fcitx {

/// `SekkaEngine::deactivate` に渡された `InputContextEvent::type()` から、
/// 未コミットの文字列をコミットしてよいかを判定する。
///
/// D-14: 実フォーカス喪失（`EventType::InputContextFocusOut`）では、宛先が
/// 別アプリになりうるため false（コミットしない）。Sekkaが`commitString`を
/// 呼ばなければ、fcitx5上流の`WaylandIMInputContextV2::commitStringDelegate`
/// がIC引数を無視してseat共有オブジェクトへ書き込むバグ（G-01.1-4）を踏む
/// 経路が存在しなくなる。
///
/// D-15: 同一アプリ内での入力メソッド切替（`EventType::InputContextSwitchInputMethod`。
/// トリガーキー・グループ切替・capability変化のいずれもこの型で届く）では、
/// 宛先が同じアプリなので true（コミットする）。
///
/// 実装は「FocusOutでない、という否定条件」ではなく、既知の値だけを許可する
/// **許可リスト** にしてある。これは意図的な設計選択であり、理由は
/// 「想定外の`EventType`はすべて安全側（コミットしない）へフォールバックする」
/// という要件（RESEARCH.md `## Security Domain` V5 Input Validation）を満たす
/// ため。否定条件だと未知の種別が誤って true になりうるが、許可リストなら
/// 未知の種別は自動的に false へ落ちる。
inline bool commitPendingOnDeactivate(EventType type) {
    return type == EventType::InputContextSwitchInputMethod;
}

} // namespace fcitx

#endif // FOCUSPOLICY_H
