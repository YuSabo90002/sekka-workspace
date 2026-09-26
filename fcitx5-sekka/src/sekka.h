// sekka.h — Sekkaエンジン・コンテキストクラス定義
#ifndef SEKKA_H
#define SEKKA_H

#include <string>

// notifications_public.h — notificationsアドオンへの任意依存インタフェース
// （D-105）。`Fcitx5::Module::Notifications`（INTERFACE ライブラリ）の
// `INTERFACE_INCLUDE_DIRECTORIES` はnotificationsモジュールのヘッダ
// ディレクトリそのもの（`.../include/Fcitx5/Module/fcitx-module/notifications`）
// を指すため、`<fcitx-module/notifications/notifications_public.h>`という
// 長い形はこのビルドでは解決しない（実測、Fcitx5ModuleNotificationsConfig.cmake）。
// 短い形を使う。
#include <notifications_public.h>
#include <fcitx-utils/inputbuffer.h>
#include <fcitx/addonfactory.h>
#include <fcitx/addonmanager.h>
#include <fcitx/inputcontextproperty.h>
#include <fcitx/inputmethodengine.h>
#include <fcitx/instance.h>

#include "sekkaconfig.h"

// libsekka C ABI前方宣言
//
// このファイルは手書きである。cbindgen生成ヘッダ（`.sekka-prefix/include/sekka/sekka.h`）は
// C++側が参照せず自動同期もされないため、C ABIを変えたらここを手で直すこと
// （02.1-RESEARCH.md Pitfall 1）。
extern "C" {
struct SekkaContextFfi;
struct SekkaDictionaryFfi;

// 辞書ロード失敗の3種別（D-64、SC6の検知側）。値はlibsekka/src/capi.rsの
// SEKKA_DICT_*定数と一致させること（片方だけ変えると古いシグネチャのまま
// コンパイルが通ってしまう）。
enum SekkaDictError {
    SEKKA_DICT_OK = 0,
    SEKKA_DICT_ERROR_INVALID_ARG = 1,
    SEKKA_DICT_ERROR_NOT_FOUND = 2,
    SEKKA_DICT_ERROR_UNREADABLE = 3,
    SEKKA_DICT_ERROR_CORRUPT = 4,
    SEKKA_DICT_ERROR_OTHER = 5,
};

SekkaContextFfi *sekka_context_new(void);
void sekka_context_free(SekkaContextFfi *ctx);
void sekka_context_reset(SekkaContextFfi *ctx);
int sekka_context_process_key_event(SekkaContextFfi *ctx, uint32_t keysym,
                                     uint32_t modifiers, int is_release);
int sekka_context_trigger(SekkaContextFfi *ctx);
char *sekka_context_get_preedit(SekkaContextFfi *ctx);
int sekka_context_get_preedit_cursor_pos(SekkaContextFfi *ctx);
char *sekka_context_poll_output(SekkaContextFfi *ctx);
int sekka_context_get_candidate_count(SekkaContextFfi *ctx);
int sekka_context_get_candidates(SekkaContextFfi *ctx, char **candidates,
                                  int max_count, int offset);
void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);
void sekka_context_confirm_candidate(SekkaContextFfi *ctx);
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);
int sekka_context_take_forward_key(SekkaContextFfi *ctx);
void sekka_free_candidate_list(char **candidates, int count);
void sekka_free_string(char *str);
const char *sekka_get_version(void);

SekkaDictionaryFfi *sekka_file_dict_new(const char *path,
                                         const char *encoding);
SekkaDictionaryFfi *sekka_file_dict_new_with_error(const char *path,
                                                    const char *encoding,
                                                    int *out_error);
SekkaDictionaryFfi *sekka_user_dict_new(const char *path,
                                         const char *encoding);
void sekka_free_dictionary(SekkaDictionaryFfi *dict);
void sekka_context_set_dictionaries(SekkaContextFfi *ctx,
                                     SekkaDictionaryFfi **dicts, int count);
int sekka_context_save_dictionaries(SekkaContextFfi *ctx);
int sekka_dictionary_save(SekkaDictionaryFfi *dict);
}

namespace fcitx {

class SekkaEngine;

/// Sekka入力コンテキストの状態
///
/// fcitx5のInputContextPropertyを継承し、各入力コンテキストごとの
/// Sekka変換状態を管理する。libsekkaのSekkaContextFfiを保持する。
class SekkaState : public InputContextProperty {
public:
    explicit SekkaState(SekkaEngine *engine, InputContext &ic);
    ~SekkaState() override;

    /// キーイベントを処理する
    void keyEvent(KeyEvent &event);

    /// コンテキストの状態をリセットする。`commitPending` が真のときだけ、
    /// 未コミットの文字列をコミットしてから状態を消す（D-14 / D-15）
    void reset(bool commitPending);

    /// libsekkaのコンテキストを返す
    SekkaContextFfi *context() const { return ctx_; }

private:
    /// プリエディット表示を更新する
    void updatePreedit();

    /// コミット出力をチェックしてアプリケーションに送信する
    void checkAndCommit();

    SekkaEngine *engine_;
    InputContext &ic_;
    SekkaContextFfi *ctx_;
};

/// Sekka入力メソッドエンジン
///
/// fcitx5のInputMethodEngineV2を継承し、Sekka入力メソッドの
/// ライフサイクルを管理する。
class SekkaEngine : public InputMethodEngineV2 {
public:
    SekkaEngine(Instance *instance);
    ~SekkaEngine() override;

    /// 入力メソッドが有効化された時に呼ばれる
    void activate(const InputMethodEntry &entry,
                  InputContextEvent &event) override;

    /// 入力メソッドが無効化された時に呼ばれる
    void deactivate(const InputMethodEntry &entry,
                    InputContextEvent &event) override;

    /// キーイベントを処理する
    void keyEvent(const InputMethodEntry &entry, KeyEvent &event) override;

    /// コンテキストの状態をリセットする
    void reset(const InputMethodEntry &entry,
               InputContextEvent &event) override;

    /// 設定を再読み込みする
    void reloadConfig() override;

    /// アドオンのデータを保存する（fcitx5の終了時・idle saveタイマー・
    /// 明示的な保存要求で呼ばれる）
    void save() override;

    /// 設定オブジェクトを返す（`Controller1.GetConfig`が使う。D-104）。
    /// `AddonInstance`の既定実装は`nullptr`を返すため、これが無いと
    /// `GetConfig`は"Failed to get addon config."で失敗する。
    const Configuration *getConfig() const override { return &config_; }

    /// 設定を受け取り、保存してから再読み込みする（`Controller1.SetConfig`が
    /// 使う。D-104）。実装は`sekka.cpp`。入力メソッド別設定
    /// （`getConfigForInputMethod`の独自override）は作らない — Sekkaの
    /// 入力メソッドは1つしかないため。
    void setConfig(const RawConfig &config) override;

    /// 設定オブジェクトへの参照を返す
    const SekkaConfig &config() const { return config_; }

    /// fcitx5インスタンスへの参照を返す
    Instance *instance() { return instance_; }

    /// 読み込み済みの辞書をコンテキストに設定する
    void applyDictionaries(SekkaContextFfi *ctx) const;

private:
    /// 設定に従って辞書を開く
    void openDictionaries();

    /// 辞書ハンドルを解放する
    void closeDictionaries();

    /// 辞書を開き直し、すべての入力コンテキストに設定し直す
    void reloadDictionaries();

    /// 辞書ロード失敗をユーザーへ通知する（D-105 / FR-009）。
    ///
    /// - 通知の失敗が入力を止めてはならない。例外を投げず、戻り値も見ない
    ///   （D-105 / D-35 / D-102の「失敗は入力を止めない」規律）
    /// - 文面にユーザーの入力履歴を載せない。出すのは辞書のパスと失敗の
    ///   種別だけである（sekka.cpp:262-264の規律）
    /// - notificationsは任意依存であり、notifications()はnullになりうる
    /// - 重複抑制は「直前と同一の(パス, 本文)の組」に限る。呼び出し側が
    ///   `dedupSlot`にマスター辞書用・ユーザー辞書用いずれか自分のドメインの
    ///   状態を渡すことで、ドメインごとに独立して抑制する（05-REVIEW CR-01。
    ///   単一の共有フィールドだと、一方のドメインの成功がもう一方のドメインの
    ///   失敗の抑制状態を消してしまい、無関係な設定変更のたびに同一失敗の
    ///   通知が再送されるバグになる）。
    void notifyDictionaryError(std::string &dedupSlot, const std::string &path,
                                const std::string &body);

    Instance *instance_;
    SekkaConfig config_;
    FactoryFor<SekkaState> factory_;

    /// マスター辞書
    SekkaDictionaryFfi *masterDict_ = nullptr;
    /// ユーザー辞書
    SekkaDictionaryFfi *userDict_ = nullptr;
    /// ユーザー辞書のパス（openDictionaries()が実際に使った値。
    /// save()の警告ログでどのファイルへの保存が失敗したかを示すために保持する）
    std::string userDictPath_;

    /// notificationsアドオンへの任意依存ローダー（D-105）。
    /// `notifications()`は`AddonInstance *`（nullになりうる）を返す
    /// メンバ関数で、`_notificationsFirstCall_`/`_notifications_`の
    /// 2メンバへ展開される。
    FCITX_ADDON_DEPENDENCY_LOADER(notifications, instance_->addonManager());

    /// マスター辞書について直前に通知した(パス, 本文)の組を連結したキー。
    /// 重複抑制用（D-105）。openDictionaries()のマスター辞書ロードが
    /// 成功するとクリアされ、成功を挟んだ後の同一失敗の再発は新規の失敗
    /// として扱われる。ユーザー辞書側の成功/失敗はこのフィールドに影響
    /// しない（05-REVIEW CR-01: ドメインごとに独立した抑制状態を持つ）。
    std::string lastNotifiedMasterDictError_;

    /// ユーザー辞書について直前に通知した(パス, 本文)の組を連結したキー。
    /// 重複抑制用（D-105）。openDictionaries()のユーザー辞書ロードが
    /// 成功するとクリアされ、成功を挟んだ後の同一失敗の再発は新規の失敗
    /// として扱われる。マスター辞書側の成功/失敗はこのフィールドに影響
    /// しない（05-REVIEW CR-01: ドメインごとに独立した抑制状態を持つ）。
    std::string lastNotifiedUserDictError_;
};

/// Sekkaアドオンファクトリ
class SekkaFactory : public AddonFactory {
public:
    AddonInstance *create(AddonManager *manager) override {
        return new SekkaEngine(manager->instance());
    }
};

} // namespace fcitx

#endif // SEKKA_H
