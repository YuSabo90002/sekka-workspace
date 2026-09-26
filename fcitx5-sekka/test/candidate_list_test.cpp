// candidate_list_test.cpp — SekkaCandidateList単体テスト（D-115/D-116）
//
// 候補ラベルの空文字列化（D-115）とクリック確定（D-116、select()→selectAt()）
// をctestで固定する。libsekkaのC ABIは`sekka.h`を直接includeして取り込む
// （`save_test.cpp:13-17`の規律。手書きの並行コピーを作らない）。
// `sekkacandidatelist.h`自体は`sekka.h`をincludeしないため、
// `sekka.cpp`（`Instance`/`InputContextManager`を要する）をリンクせずに
// このファイル単体でテストできる。

#include "sekkacandidatelist.h"

#include "sekka.h"

#include <gtest/gtest.h>

#include <string>

namespace {

using fcitx::SekkaCandidateList;

// 選び直し状態を作る（basic_test.cpp:118-140と同じ、辞書不要の手順）。
// 'K' → 'a' → Ctrl-J（確定表示状態）→ Ctrl-J（選び直し）で、候補数2件以上・
// 2番目が「カ」になることが既存テストで実測済み。
SekkaContextFfi *EnterReselectState() {
    auto *ctx = sekka_context_new();
    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_trigger(ctx);
    sekka_context_trigger(ctx);
    return ctx;
}

} // namespace

// D-115: 選び直し状態のすべての候補ラベルが空文字列である。存在しない
// 番号選択操作をUIが示唆しない。
TEST(SekkaCandidateListTest, LabelsAreEmpty) {
    auto *ctx = EnterReselectState();
    SekkaCandidateList list(ctx);
    ASSERT_GE(list.size(), 2);
    for (int idx = 0; idx < list.size(); ++idx) {
        EXPECT_TRUE(list.label(idx).toString().empty())
            << "idx=" << idx << " label=\"" << list.label(idx).toString()
            << "\"";
    }
    sekka_context_free(ctx);
}

// labels_とcandidates_の要素数が一致し続ける（label(idx)/candidate(idx)が
// size()未満のどのidxでも例外を投げない）。
TEST(SekkaCandidateListTest, LabelCountMatchesCandidateCount) {
    auto *ctx = EnterReselectState();
    SekkaCandidateList list(ctx);
    ASSERT_GE(list.size(), 1);
    for (int idx = 0; idx < list.size(); ++idx) {
        EXPECT_NO_THROW({
            list.label(idx);
            list.candidate(idx);
        });
    }
    sekka_context_free(ctx);
}

// D-116の要点: 2番目の候補をクリックすると2番目がコミットされる（1番目では
// ない）。絶対インデックスの配線の回帰テスト。
TEST(SekkaCandidateListTest, SelectCommitsTheClickedCandidateNotTheFirst) {
    auto *ctx = EnterReselectState();
    int calls = 0;
    SekkaCandidateList list(ctx, [&calls] { ++calls; });
    ASSERT_GE(list.size(), 2);

    std::string secondText = list.candidate(1).text().toString();
    list.candidate(1).select(nullptr);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, secondText.c_str());
    sekka_free_string(output);

    EXPECT_EQ(sekka_context_get_candidate_count(ctx), 0);
    EXPECT_EQ(calls, 1);

    sekka_context_free(ctx);
}

// コールバックを渡さずに構築してもクラッシュせず、libsekka側の確定は行われる。
TEST(SekkaCandidateListTest, SelectWithoutCallbackDoesNotCrash) {
    auto *ctx = EnterReselectState();
    SekkaCandidateList list(ctx);
    ASSERT_GE(list.size(), 1);

    list.candidate(0).select(nullptr);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    sekka_free_string(output);

    sekka_context_free(ctx);
}

// 既存のページング挙動の回帰（候補が1ページに収まる状態）。
TEST(SekkaCandidateListTest, PagingApiUnchanged) {
    auto *ctx = EnterReselectState();
    SekkaCandidateList list(ctx);
    ASSERT_LT(list.size(), 10) << "1ページに収まる前提のテスト";

    EXPECT_FALSE(list.hasPrev());
    EXPECT_FALSE(list.hasNext());
    EXPECT_EQ(list.currentPage(), 0);
    EXPECT_EQ(list.totalPages(), 1);

    list.nextCandidate();
    EXPECT_EQ(list.cursorIndex(), 1);

    sekka_context_free(ctx);
}
