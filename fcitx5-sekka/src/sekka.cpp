// sekka.cpp — Sekkaエンジン・コンテキスト実装
#include "sekka.h"

#include <fcitx-config/iniparser.h>
#include <fcitx-utils/log.h>
#include <fcitx-utils/utf8.h>
#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>
#include <fcitx/userinterfacemanager.h>

#include <cstdlib>
#include <cstring>
#include <filesystem>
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
    uint32_t keysym = key.sym();
    uint32_t modifiers = 0;

    // Ctrlモディファイヤの変換
    if (key.states().test(KeyState::Ctrl)) {
        modifiers |= 0x4; // Ctrl ビット
    }

    int consumed =
        sekka_context_process_key_event(ctx_, keysym, modifiers, 0);

    if (consumed) {
        event.filterAndAccept();
        updatePreedit();
        checkAndCommit();
    }
}

void SekkaState::reset() {
    if (ctx_) {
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

        // コミット後にプリエディットをクリアする
        ic_.inputPanel().reset();
        ic_.updatePreedit();
        ic_.updateUserInterface(UserInterfaceComponent::InputPanel);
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
