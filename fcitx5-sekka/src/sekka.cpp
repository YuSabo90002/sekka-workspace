// sekka.cpp — Sekkaエンジン・コンテキスト実装
#include "sekka.h"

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

    int consumed =
        sekka_context_process_key_event(ctx_, keysym, modifiers, 0);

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

void SekkaState::reset() {
    if (ctx_) {
        // 未送信の確定表示候補・選び直し中の選択候補を、状態を消す前に
        // コミットする（D-08改。sekka_context_confirm_candidateは
        // finalize_staged()へ委譲するようになった）。フォーカス移動・
        // 入力メソッド切替・リセットで黙って状態を消すと打った語が
        // 失われるため。D-14/D-15の「別アプリへは送らない／同じアプリ内
        // なら送る」の区別は本プランの範囲外で、後続プランが実装する。
        sekka_context_confirm_candidate(ctx_);
        checkAndCommit();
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
            ic_.inputPanel().setCandidateList(
                std::make_unique<SekkaCandidateList>(ctx_));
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

void SekkaState::applyPendingDelete() {
    if (!ctx_) {
        return;
    }

    int n = sekka_context_take_pending_delete(ctx_);
    if (n <= 0) {
        return;
    }

    if (ic_.capabilityFlags().test(CapabilityFlag::SurroundingText)) {
        ic_.deleteSurroundingText(-n, static_cast<unsigned int>(n));
    } else {
        // SurroundingText非対応アプリ向けのベストエフォートフォールバック
        // (fcitx5-keyman方式を踏襲。RESEARCH.md Pattern 1)
        for (int i = 0; i < n; ++i) {
            ic_.forwardKey(Key(FcitxKey_BackSpace), false);
            ic_.forwardKey(Key(FcitxKey_BackSpace), true);
        }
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
        state->reset();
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
        state->reset();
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
        state->reset();
    }
}

void SekkaEngine::reloadConfig() {
    fcitx::readAsIni(config_, "conf/sekka.conf");
    reloadDictionaries();
}

void SekkaEngine::reloadDictionaries() {
    auto &icManager = instance_->inputContextManager();

    // sled は同じ辞書を二重に開けないため、各コンテキストの参照を外してから閉じる
    icManager.foreach([this](InputContext *ic) {
        sekka_context_set_dictionaries(ic->propertyFor(&factory_)->context(),
                                       nullptr, 0);
        return true;
    });
    closeDictionaries();
    openDictionaries();
    icManager.foreach([this](InputContext *ic) {
        applyDictionaries(ic->propertyFor(&factory_)->context());
        return true;
    });
}

void SekkaEngine::openDictionaries() {
    // マスター辞書を読み込む
    auto dictPath = config_.dictionaryPath.value();
    if (!dictPath.empty()) {
        masterDict_ = sekka_file_dict_new(dictPath.c_str(), "UTF-8");
        if (!masterDict_) {
            FCITX_WARN() << "マスター辞書のロードに失敗しました: " << dictPath;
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
