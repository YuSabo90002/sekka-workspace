// sekka.cpp — Sekkaエンジン・コンテキスト実装
#include "sekka.h"

#include "focuspolicy.h"
#include "sekkacandidatelist.h"

#include <fcitx-config/iniparser.h>
#include <fcitx-utils/key.h>
#include <fcitx-utils/log.h>
#include <fcitx-utils/utf8.h>
#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>
#include <fcitx/userinterfacemanager.h>

#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <memory>
#include <string>
#include <unistd.h>
#include <vector>

namespace fcitx {

// === SekkaState 実装 ===

SekkaState::SekkaState(SekkaEngine *engine, InputContext &ic)
    : engine_(engine), ic_(ic), ctx_(sekka_context_new()) {
    if (ctx_) {
        engine_->applyDictionaries(ctx_);
    }
}

SekkaState::~SekkaState() {
    if (ctx_) {
        sekka_context_free(ctx_);
        ctx_ = nullptr;
    }
}

void SekkaState::keyEvent(KeyEvent &event) {
    if (!ctx_) {
        return;
    }

    // キーリリースは無視する
    if (event.isRelease()) {
        return;
    }

    auto key = event.key();

    // 修飾キー単独の押下はlibsekkaにも渡さない（libsekkaも0を返すが、
    // そもそも渡さない。D-03）
    if (key.isModifier()) {
        return;
    }

    uint32_t keysym = key.sym();
    uint32_t modifiers = 0;

    // Ctrl/Alt/Superモディファイヤの変換（fcitx5のKeyStateと同じビット値）
    if (key.states().test(KeyState::Ctrl)) {
        modifiers |= 0x4; // Ctrl ビット
    }
    if (key.states().test(KeyState::Alt)) {
        modifiers |= 0x8; // Alt ビット
    }
    if (key.states().test(KeyState::Super)) {
        modifiers |= 0x40; // Super ビット
    }

    // D-108/D-111: トリガーキー判定はここ（isModifier()の早期returnより後、
    // libsekkaへ渡す前）で行う。判定順はトリガーが先 — ローマ字バッファへ
    // 入る通常のキー（例: `space`単独）をTriggerKeyに割り当てても弾かれず、
    // トリガーとして働く（D-111）。一致しないキーは従来どおり
    // `sekka_context_process_key_event`へ流す。このelse枝が既存の唯一の
    // 呼び出し経路であり、`sekka_context_process_key_event`のシグネチャも
    // 呼び出し方も変えない（D-110）。
    //
    // 両辺の`normalize()`（実機デバッグで判明した必須の前処理）:
    // `Key::normalize()`のドキュメントコメント（`fcitx-utils/key.h:150-157`）
    // は「Shift + a-zはA-Zへ畳み込む。configのキーはcaseを気にしなくてよい」
    // と説明するが、実際に効かせるには**両辺**を正規化する必要があると
    // 実機ログで確認した: フロントエンドから届く`Ctrl+j`の生キーは既に
    // `Key::toString()`で"Control+J"（大文字）と表示される正規化済みの形で
    // 渡ってくる一方、`config().triggerKey.value()`はiniファイルに書いた
    // ままの大文字小文字（既定値・本ファイルの`sekka.conf`はともに小文字
    // "Control+j"）を保持する。`Key::check()`は完全一致判定のため、
    // 大文字"Control+J"と小文字"Control+j"は一致しない
    // （`check()==0`を実機ログで確認）。`tk.normalize()`で config 側も
    // 大文字へ畳み込むと一致する（`check()==1`）。`keysym`/`modifiers`
    // （上で計算済み、非トリガー経路へそのまま渡す）は生の値のまま変えない
    // — 正規化は判定にのみ用いる。
    int consumed;
    const auto &configuredTriggerKeys = engine_->config().triggerKey.value();
    std::vector<Key> normalizedTriggerKeys;
    normalizedTriggerKeys.reserve(configuredTriggerKeys.size());
    for (const auto &configuredKey : configuredTriggerKeys) {
        normalizedTriggerKeys.push_back(configuredKey.normalize());
    }
    if (key.normalize().checkKeyList(normalizedTriggerKeys)) {
        consumed = sekka_context_trigger(ctx_);
    } else {
        consumed =
            sekka_context_process_key_event(ctx_, keysym, modifiers, 0);
    }

    if (consumed) {
        event.filterAndAccept();
        checkAndCommit();
        updatePreedit();
        // ローマ字のまま確定した非文字キー・選び直し中のその他のキーは、
        // 確定出力とプリエディット更新の後で同じキーをアプリへ転送する
        // （D-03/D-09。RESEARCH Pattern 2: 確定文字列は転送するキーより
        //  先にクライアントへ届くことがfcitx5で保証されている）
        if (sekka_context_take_forward_key(ctx_)) {
            ic_.forwardKey(event.rawKey(), false);
        }
    }
}

void SekkaState::reset(bool commitPending) {
    // D-14/D-15: フォーカス移動・入力メソッド切替・明示的リセットのいずれで
    // 呼ばれたかによって、未コミットの文字列を扱う規則が対称に分かれる。
    // `commitPending` が真のとき（D-15。同一アプリ内の入力メソッド切替、
    // または明示的なリセット）だけ、未送信の確定表示候補・選び直し中の
    // 選択候補を状態を消す前にコミット出力へ反映する。
    // `commitPending` が偽のとき（D-14。実フォーカス喪失で宛先が別アプリに
    // なりうる）は、コミット出力への反映を一切行わず状態を捨てて
    // プリエディットをクリアするだけにする。これはfcitx5上流の
    // commitStringDelegateがIC引数を無視するバグ（G-01.1-4）を、
    // そもそもcommitStringを呼ばないことで踏まなくする設計。
    // libsekka側のコンテキストクリア自体とパネルのリセットは、
    // コミットの有無にかかわらず常に行う。
    if (ctx_) {
        if (commitPending) {
            sekka_context_confirm_candidate(ctx_);
            checkAndCommit();
        }
        sekka_context_reset(ctx_);
    }
    ic_.inputPanel().reset();
    ic_.updatePreedit();
    ic_.updateUserInterface(UserInterfaceComponent::InputPanel);
}

void SekkaState::updatePreedit() {
    if (!ctx_) {
        return;
    }

    char *preeditStr = sekka_context_get_preedit(ctx_);
    if (preeditStr) {
        auto &inputPanel = ic_.inputPanel();
        inputPanel.reset();

        std::string preedit(preeditStr);
        sekka_free_string(preeditStr);

        if (!preedit.empty()) {
            Text preeditText;
            preeditText.append(preedit);
            preeditText.setCursor(preedit.size());
            if (ic_.capabilityFlags().test(CapabilityFlag::Preedit)) {
                ic_.inputPanel().setClientPreedit(preeditText);
            } else {
                ic_.inputPanel().setPreedit(preeditText);
            }
        }

        // 候補ウィンドウは選び直し中（候補数 > 0）のときだけ表示する（D-04/D-08）
        if (sekka_context_get_candidate_count(ctx_) > 0) {
            // D-116: 候補のクリック確定（SekkaCandidateWord::select()→
            // selectAt()）の後にこのコールバックが呼ばれる。keyEvent()の
            // consumed後（本ファイル78-79行付近）と同じ2手順・同じ順序を
            // 呼ぶことで、クリック確定の出力経路をキー入力の出力経路と
            // 一致させる。
            ic_.inputPanel().setCandidateList(
                std::make_unique<SekkaCandidateList>(
                    ctx_, [this] {
                        checkAndCommit();
                        updatePreedit();
                    }));
        }

        ic_.updatePreedit();
        ic_.updateUserInterface(UserInterfaceComponent::InputPanel);
    }
}

void SekkaState::checkAndCommit() {
    if (!ctx_) {
        return;
    }

    char *output = sekka_context_poll_output(ctx_);
    if (output) {
        std::string commitStr(output);
        sekka_free_string(output);

        if (!commitStr.empty()) {
            ic_.commitString(commitStr);
        }
        // パネルのリセットとプリエディット更新は行わない。
        // 直後に呼ばれるupdatePreedit()が常にパネルを作り直す。
    }
}

// === SekkaEngine 実装 ===

SekkaEngine::SekkaEngine(Instance *instance)
    : instance_(instance),
      factory_(
          [this](InputContext &ic) { return new SekkaState(this, ic); }) {
    // 登録時に既存の入力コンテキストの SekkaState が生成されるため、
    // 先に設定と辞書を読み込んでおく
    fcitx::readAsIni(config_, "conf/sekka.conf");
    openDictionaries();
    instance_->inputContextManager().registerProperty("sekkaState",
                                                       &factory_);
}

SekkaEngine::~SekkaEngine() { closeDictionaries(); }

void SekkaEngine::activate(const InputMethodEntry & /*entry*/,
                            InputContextEvent &event) {
    auto *ic = event.inputContext();
    auto *state = ic->propertyFor(&factory_);
    if (state) {
        // フォーカスイン直後はコミット対象となる未確定の状態がないため、
        // 常にfalse（D-14/D-15の対象外）
        state->reset(false);
    }
}

void SekkaEngine::deactivate(const InputMethodEntry & /*entry*/,
                              InputContextEvent &event) {
    // D-11観察用: どのフォーカスイベント種別でdeactivateが呼ばれたかを記録する。
    // ユーザーが入力した文字列（ローマ字・候補・コミット文字列）は出力しない。
    FCITX_DEBUG() << "SekkaEngine::deactivate event.type()="
                  << static_cast<int>(event.type());
    auto *ic = event.inputContext();
    auto *state = ic->propertyFor(&factory_);
    if (state) {
        // D-14/D-15: event.type()で実フォーカス喪失（コミットしない）と
        // 同一アプリ内の入力メソッド切替（コミットする）を区別する。
        // 想定外のEventTypeはcommitPendingOnDeactivateが安全側へ倒す。
        state->reset(commitPendingOnDeactivate(event.type()));
    }
}

void SekkaEngine::keyEvent(const InputMethodEntry & /*entry*/,
                            KeyEvent &event) {
    auto *ic = event.inputContext();
    auto *state = ic->propertyFor(&factory_);
    if (state) {
        state->keyEvent(event);
    }
}

void SekkaEngine::reset(const InputMethodEntry & /*entry*/,
                         InputContextEvent &event) {
    // D-11観察用: どのフォーカスイベント種別でresetが呼ばれたかを記録する。
    // アプリ内クリック（RESEARCH.md Open Questions Q1）がここに到達するかを
    // 実機で確認するためのログで、ユーザーが入力した文字列は出力しない。
    FCITX_DEBUG() << "SekkaEngine::reset event.type()="
                  << static_cast<int>(event.type());
    auto *ic = event.inputContext();
    auto *state = ic->propertyFor(&factory_);
    if (state) {
        // 明示的なリセット（InputContextReset）はfcitx5コアが
        // ic->hasFocus()を保証しており、宛先は常に同じアプリ。
        // D-15と同じ扱いで常にコミットする
        state->reset(true);
    }
}

void SekkaEngine::reloadConfig() {
    fcitx::readAsIni(config_, "conf/sekka.conf");
    reloadDictionaries();
}

// D-104: `Controller1.SetConfig` が届けた `RawConfig` を取り込み、既存の
// `reloadConfig()` 経路（ファイルへの保存＋`reloadDictionaries()`）へ合流させる。
// 新しいリセット経路・新しい保存経路は作らない — 辞書パス変更の
// 「再起動なしの反映」も、`reloadDictionaries()`が通す
// `reset(true)`（コミットしてから消す。D-15）の規律も、この既存経路のまま効く。
//
// `config_.load(config, true)` の第2引数 `partial=true` は、configtoolが
// フル設定を送るのに対しE2Eが1項目だけ送れるようにするため（未指定の項目は
// 現在値を保つ）。
void SekkaEngine::setConfig(const RawConfig &config) {
    config_.load(config, true);
    if (!fcitx::safeSaveAsIni(config_, "conf/sekka.conf")) {
        // D-102と同じ規律: 読み・語・候補列は出さず、パスだけを警告ログに出す。
        // 保存失敗でも入力は止めない。
        FCITX_WARN() << "Sekka設定の保存に失敗しました: conf/sekka.conf";
    }
    reloadConfig();
}

// D-98②（save()フックのみ）: fcitx5コアが終了時・idle saveタイマー
// （既定AutoSavePeriod=30分）・D-Bus経由の明示的な保存要求のいずれかで
// AddonInstance::save()を呼んだときにユーザー辞書をディスクへ落とす。
// sledはUserDict::open内で既にflush_every_ms既定（500ms）とDb Drop時の
// フラッシュを行っているため、このフックが耐久性そのものに足すものは無い
// （04-SAVE-TIMING.md）。ここが足すのは明示的なタイミング制御と、保存失敗の
// 可観測化（D-102）である。
//
// D-102: 戻り値が非0でも例外を投げず、警告ログを出すだけで入力は一切止めない
// （コミット・変換・プリエディットのいずれの経路もブロックしない。D-35）。
// ユーザーへの通知（notificationsアドオン連携）はFR-009 / Phase 5の担当
// （D-65）であり、ここではやらない。マスター辞書は読み取り専用なので
// 保存対象にしない（呼んでも意味が無く、余計な呼び出し経路を増やすだけ）。
void SekkaEngine::save() {
    if (!userDict_) {
        return;
    }
    int rc = sekka_dictionary_save(userDict_);
    if (rc != 0) {
        // 読み・語・候補列などユーザーの入力履歴は載せない。辞書パスと
        // 戻り値だけを警告ログに出す。
        FCITX_WARN() << "ユーザー辞書の保存に失敗しました: " << userDictPath_
                     << " (code=" << rc << ")";
    }
}

void SekkaEngine::reloadDictionaries() {
    auto &icManager = instance_->inputContextManager();

    // sled は同じ辞書を二重に開けないため、各コンテキストの参照を外してから閉じる。
    //
    // 外す前に必ず reset(true) を通す（01.2-REVIEW WR-03 / 01.4-REVIEW CR-01）。
    // `sekka_context_set_dictionaries` は内部で `SekkaContext::reset()` を呼び、
    // 未送信の確定表示候補（Ctrl-Jでプリエディットに置かれた語）もローマ字
    // バッファも無条件に破棄する。設定画面で辞書パスを保存した瞬間に、別の窓で
    // 入力中だった語が無音で失われるため、D-15 と同じ規律（同一アプリ内の明示的な
    // 状態変更なのでコミットしてから消す）をここにも適用する。捨てる側（D-14）に
    // しないのは、設定保存はフォーカス喪失ではなくユーザーの明示操作であり、
    // 宛先の入力コンテキストが別アプリに変わっていないため。
    icManager.foreach([this](InputContext *ic) {
        auto *state = ic->propertyFor(&factory_);
        if (state) {
            state->reset(true);
            sekka_context_set_dictionaries(state->context(), nullptr, 0);
        }
        return true;
    });
    closeDictionaries();
    openDictionaries();
    icManager.foreach([this](InputContext *ic) {
        auto *state = ic->propertyFor(&factory_);
        if (state) {
            applyDictionaries(state->context());
        }
        return true;
    });
}

// D-105 / FR-009: 辞書のロードに失敗したことをnotificationsアドオン経由で
// ユーザーへ伝える。openDictionaries()の全失敗分岐（拒否 + D-64の3種別 +
// default + ユーザー辞書ロード失敗）から呼ばれる。
//
// - 通知の失敗が入力を止めてはならない。例外を投げず、戻り値（通知ID）も
//   見ない（D-105 / D-35 / D-102の「失敗は入力を止めない」規律）
// - 文面にユーザーの入力履歴を載せない。出すのは辞書のパスと失敗の種別
//   だけである（sekka.cpp:262-264の規律をここにも適用する）
// - notificationsは任意依存であり、notifications()はnullになりうる
//   （notificationsアドオンが無効・ロード失敗のとき）。nullなら何もせず
//   既存のFCITX_WARNだけが残る
// - 重複抑制は「直前と同一の(パス, 本文)の組」に限る。reloadDictionaries()が
//   同じ設定で何度も呼ばれても通知が積み上がらないようにする。
//   呼び出し側はマスター辞書用・ユーザー辞書用いずれか自分のドメインの
//   `dedupSlot`を渡す。openDictionaries()側でそのドメインのロードが
//   一度でも成功すると当該`dedupSlot`はクリアされるため、成功を挟んで
//   同一の失敗が再発した場合は新規の失敗として通知される。ドメインごとに
//   別のスロットを使うため、一方のドメインの成功がもう一方のドメインの
//   失敗の抑制状態に影響することはない（05-REVIEW CR-01。単一の共有
//   フィールドでは、片方の成功がもう片方の失敗の重複抑制キーを消してしまい、
//   無関係な設定変更のたびに同一失敗が再通知されるバグになっていた）
void SekkaEngine::notifyDictionaryError(std::string &dedupSlot,
                                         const std::string &path,
                                         const std::string &body) {
    auto key = path + "\n" + body;
    if (key == dedupSlot) {
        return;
    }
    auto *n = notifications();
    if (!n) {
        return;
    }
    n->call<fcitx::INotifications::sendNotification>(
        "sekka", 0, "dialog-error", "Sekka: 辞書を読み込めませんでした", body,
        std::vector<std::string>{}, 5000, fcitx::NotificationActionCallback{},
        fcitx::NotificationClosedCallback{});
    dedupSlot = key;
}

void SekkaEngine::openDictionaries() {
    // マスター辞書を読み込む
    auto dictPath = config_.dictionaryPath.value();
    if (!dictPath.empty() && ::access(dictPath.c_str(), W_OK) == 0) {
        // 02.1-REVIEW CR-01: マスター辞書はmmapされ、マップ中にファイルが
        // 書き換えられるとSIGBUSでfcitx5プロセス全体が落ちる（catch_unwindでは
        // 捕捉できない）。この安全性はコメント上「root所有644・パッケージ管理下」
        // という運用に依存しているが、`dictionaryPath`は設定UIから一般ユーザーが
        // 任意のパスへ変更できるため、実行中のユーザー自身が書き込み可能な
        // パスは最低限ここで拒否する（起動プロセスの実UIDで書き込み可能 =
        // そのユーザーがマップ中に再書き込みしてSIGBUSを誘発できる）。
        FCITX_WARN() << "マスター辞書パスが書き込み可能なため安全のためロードを"
                        "拒否します（root所有・644での配置を推奨）: "
                     << dictPath;
        // notifyDictionaryError()はdictPath.clear()より前に呼ぶこと
        // （クリア後だとパスが空になり通知の文面に載せられない）。
        // dictPath.clear()自体はここでは変えない — 拒否された辞書が
        // ロードされないという振る舞いはD-105が「一切変えない」と明記している
        // （02.1-REVIEW CR-01。mmap中の書き換えによるSIGBUS回避）。
        notifyDictionaryError(
            lastNotifiedMasterDictError_, dictPath,
            "マスター辞書パスが書き込み可能なため安全のためロードを"
            "拒否しました（root所有・644での配置を推奨）: " +
                dictPath);
        dictPath.clear();
    }
    if (!dictPath.empty()) {
        int dictError = SEKKA_DICT_OK;
        masterDict_ = sekka_file_dict_new_with_error(dictPath.c_str(), "UTF-8",
                                                      &dictError);
        if (!masterDict_) {
            // D-64/SC6: 辞書ロード失敗の3種別を区別したログを出す。
            // D-105/FR-009: 同じ文面をnotificationsアドオン経由でユーザーへ
            // 伝える（planner追加分。D-105が列挙する「拒否 + 3種別」に
            // ユーザー辞書のロード失敗も同じ問題として加える。スコープの
            // 縮小ではなく、同じ意図の範囲内での追加である）。
            switch (dictError) {
            case SEKKA_DICT_ERROR_NOT_FOUND:
                FCITX_WARN() << "マスター辞書が見つかりません: " << dictPath;
                notifyDictionaryError(lastNotifiedMasterDictError_, dictPath,
                                      "マスター辞書が見つかりません: " +
                                          dictPath);
                break;
            case SEKKA_DICT_ERROR_UNREADABLE:
                FCITX_WARN()
                    << "マスター辞書を開けません（権限を確認してください）: "
                    << dictPath;
                notifyDictionaryError(
                    lastNotifiedMasterDictError_, dictPath,
                    "マスター辞書を開けません（権限を確認してください）: " +
                        dictPath);
                break;
            case SEKKA_DICT_ERROR_CORRUPT:
                FCITX_WARN()
                    << "マスター辞書が壊れています（形式またはバージョンが不正）: "
                    << dictPath;
                notifyDictionaryError(
                    lastNotifiedMasterDictError_, dictPath,
                    "マスター辞書が壊れています（形式またはバージョンが不正）: " +
                        dictPath);
                break;
            default:
                FCITX_WARN() << "マスター辞書のロードに失敗しました: "
                             << dictPath;
                notifyDictionaryError(lastNotifiedMasterDictError_, dictPath,
                                      "マスター辞書のロードに失敗しました: " +
                                          dictPath);
                break;
            }
        } else {
            // 05-REVIEW CR-01: ロード成功時にマスター辞書ドメイン自身の
            // 重複抑制状態のみをクリアする。クリアしないと、直前に失敗した
            // (パス, 本文)の組が成功を挟んで再発しても、
            // notifyDictionaryError()が同じキーとして黙って抑制してしまう。
            // ユーザー辞書側のスロットには触れない（ドメインが独立している
            // ため、片方の成功でもう片方の失敗の抑制状態を消してはならない）。
            lastNotifiedMasterDictError_.clear();
        }
    }

    // ユーザー辞書を読み込む
    auto userDictPath = config_.userDictionaryPath.value();
    if (userDictPath.empty()) {
        // デフォルトパスを生成する
        auto *home = std::getenv("HOME");
        if (home) {
            userDictPath = std::string(home) +
                           "/.local/share/fcitx5/sekka/user-dict.db";
        }
    }
    if (!userDictPath.empty()) {
        // ディレクトリが存在しない場合は作成する
        auto parentDir = std::filesystem::path(userDictPath).parent_path();
        if (!parentDir.empty()) {
            std::filesystem::create_directories(parentDir);
        }
        userDict_ = sekka_user_dict_new(userDictPath.c_str(), "UTF-8");
        if (!userDict_) {
            FCITX_WARN() << "ユーザー辞書のロードに失敗しました: "
                         << userDictPath;
            // D-105/FR-009: マスター辞書と同じ通知経路に乗せる（planner
            // 追加分。ユーザー辞書の失敗も同じopenDictionaries()内の
            // 同種の問題であるため）。ドメインが異なるため、抑制スロットは
            // マスター辞書用とは別の`lastNotifiedUserDictError_`を使う
            // （05-REVIEW CR-01）。
            notifyDictionaryError(lastNotifiedUserDictError_, userDictPath,
                                  "ユーザー辞書のロードに失敗しました: " +
                                      userDictPath);
        } else {
            // save()の警告ログでどのファイルへの保存が失敗したかを示すために
            // 実際に使ったパスを保持する（D-102）。
            userDictPath_ = userDictPath;
            // 05-REVIEW CR-01: ロード成功時にユーザー辞書ドメイン自身の
            // 重複抑制状態のみをクリアする（マスター辞書側と同じ理由だが、
            // スロットは独立している。片方の成功でもう片方の失敗の抑制
            // 状態を消してはならない）。
            lastNotifiedUserDictError_.clear();
        }
    }
}

void SekkaEngine::closeDictionaries() {
    if (masterDict_) {
        sekka_free_dictionary(masterDict_);
        masterDict_ = nullptr;
    }
    if (userDict_) {
        sekka_free_dictionary(userDict_);
        userDict_ = nullptr;
        userDictPath_.clear();
    }
}

void SekkaEngine::applyDictionaries(SekkaContextFfi *ctx) const {
    if (!ctx) {
        return;
    }

    // ユーザー辞書を先に配置して優先する。ハンドルの所有権はエンジンに残る
    std::vector<SekkaDictionaryFfi *> dicts;
    if (userDict_) {
        dicts.push_back(userDict_);
    }
    if (masterDict_) {
        dicts.push_back(masterDict_);
    }
    sekka_context_set_dictionaries(ctx, dicts.data(),
                                   static_cast<int>(dicts.size()));
}

} // namespace fcitx

// FCITX_ADDON_FACTORY_V2マクロによるファクトリ登録
FCITX_ADDON_FACTORY_V2(sekka, fcitx::SekkaFactory);
