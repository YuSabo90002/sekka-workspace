// sekkacandidatelist.h — Sekka候補リスト実装ヘッダー
#ifndef SEKKA_CANDIDATE_LIST_H
#define SEKKA_CANDIDATE_LIST_H

#include <fcitx/candidatelist.h>

#include <string>
#include <vector>

// libsekka C ABI前方宣言
extern "C" {
struct SekkaContextFfi;
int sekka_context_get_candidate_count(SekkaContextFfi *ctx);
int sekka_context_get_candidates(SekkaContextFfi *ctx, char **candidates,
                                  int max_count, int offset);
void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);
void sekka_context_confirm_candidate(SekkaContextFfi *ctx);
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);
void sekka_free_candidate_list(char **candidates, int count);
}

namespace fcitx {

/// Sekka候補リスト
///
/// fcitx5のCandidateList、CursorMovableCandidateList、
/// PageableCandidateListを実装する。
/// libsekkaのSekkaContextFfiから候補を取得し表示する。
class SekkaCandidateList : public CandidateList,
                           public CursorMovableCandidateList,
                           public PageableCandidateList {
public:
    explicit SekkaCandidateList(SekkaContextFfi *ctx);

    // CandidateList
    const Text &label(int idx) const override;
    const CandidateWord &candidate(int idx) const override;
    int size() const override;
    int cursorIndex() const override;
    CandidateLayoutHint layoutHint() const override;

    // CursorMovableCandidateList
    void prevCandidate() override;
    void nextCandidate() override;

    // PageableCandidateList
    bool hasPrev() const override;
    bool hasNext() const override;
    void prev() override;
    void next() override;

    bool usedNextBefore() const override { return false; }
    int totalPages() const override;
    int currentPage() const override;
    void setPage(int page) override;

private:
    /// 現在のページの候補を読み込む
    void loadCandidates();

    SekkaContextFfi *ctx_;
    int totalSize_;
    int cursorIndex_;
    int pageStart_;
    static constexpr int pageSize_ = 10;

    /// 候補ワードのラッパー
    class SekkaCandidateWord : public CandidateWord {
    public:
        SekkaCandidateWord(const std::string &text);
        void select(InputContext *ic) const override;

    private:
    };

    std::vector<Text> labels_;
    std::vector<std::unique_ptr<SekkaCandidateWord>> candidates_;
};

} // namespace fcitx

#endif // SEKKA_CANDIDATE_LIST_H
