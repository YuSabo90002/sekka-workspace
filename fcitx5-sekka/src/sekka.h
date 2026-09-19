// sekka.h — Sekkaエンジン・コンテキストクラス定義
#ifndef SEKKA_H
#define SEKKA_H

#include <fcitx-utils/inputbuffer.h>
#include <fcitx/addonfactory.h>
#include <fcitx/addonmanager.h>
#include <fcitx/inputcontextproperty.h>
#include <fcitx/inputmethodengine.h>
#include <fcitx/instance.h>

#include "sekkaconfig.h"

// libsekka C ABI前方宣言
extern "C" {
struct SekkaContextFfi;
struct SekkaDictionaryFfi;

SekkaContextFfi *sekka_context_new(void);
void sekka_context_free(SekkaContextFfi *ctx);
void sekka_context_reset(SekkaContextFfi *ctx);
int sekka_context_process_key_event(SekkaContextFfi *ctx, uint32_t keysym,
                                     uint32_t modifiers, int is_release);
char *sekka_context_get_preedit(SekkaContextFfi *ctx);
int sekka_context_get_preedit_cursor_pos(SekkaContextFfi *ctx);
char *sekka_context_poll_output(SekkaContextFfi *ctx);
int sekka_context_get_candidate_count(SekkaContextFfi *ctx);
int sekka_context_get_candidates(SekkaContextFfi *ctx, char **candidates,
                                  int max_count, int offset);
void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);
void sekka_context_confirm_candidate(SekkaContextFfi *ctx);
int sekka_context_take_pending_delete(SekkaContextFfi *ctx);
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);
int sekka_context_take_forward_key(SekkaContextFfi *ctx);
void sekka_free_candidate_list(char **candidates, int count);
void sekka_free_string(char *str);
const char *sekka_get_version(void);

SekkaDictionaryFfi *sekka_file_dict_new(const char *path,
                                         const char *encoding);
SekkaDictionaryFfi *sekka_user_dict_new(const char *path,
                                         const char *encoding);
void sekka_free_dictionary(SekkaDictionaryFfi *dict);
void sekka_context_set_dictionaries(SekkaContextFfi *ctx,
                                     SekkaDictionaryFfi **dicts, int count);
int sekka_context_save_dictionaries(SekkaContextFfi *ctx);
void sekka_context_set_trigger_key(SekkaContextFfi *ctx, uint32_t keysym,
                                    uint32_t modifiers);
void sekka_context_set_fuzzy_threshold(SekkaContextFfi *ctx, double threshold);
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

    /// コンテキストの状態をリセットする
    void reset();

    /// libsekkaのコンテキストを返す
    SekkaContextFfi *context() const { return ctx_; }

private:
    /// プリエディット表示を更新する
    void updatePreedit();

    /// コミット出力をチェックしてアプリケーションに送信する
    void checkAndCommit();

    /// 選び直しに入った直前確定語をアプリから削除する
    void applyPendingDelete();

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

    Instance *instance_;
    SekkaConfig config_;
    FactoryFor<SekkaState> factory_;

    /// マスター辞書
    SekkaDictionaryFfi *masterDict_ = nullptr;
    /// ユーザー辞書
    SekkaDictionaryFfi *userDict_ = nullptr;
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
