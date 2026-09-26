// sekkacandidatelist.cpp — Sekka候補リスト実装
#include "sekkacandidatelist.h"

#include <algorithm>
#include <cstring>
#include <string>

namespace fcitx {

// === SekkaCandidateWord 実装 ===

SekkaCandidateList::SekkaCandidateWord::SekkaCandidateWord(
    const std::string &text, SekkaCandidateList *owner, int absoluteIndex)
    : owner_(owner), absoluteIndex_(absoluteIndex) {
    setText(Text(text));
}

void SekkaCandidateList::SekkaCandidateWord::select(
    InputContext * /*ic*/) const {
    if (owner_) {
        owner_->selectAt(absoluteIndex_);
    }
}

// === SekkaCandidateList 実装 ===

SekkaCandidateList::SekkaCandidateList(SekkaContextFfi *ctx,
                                       SelectCallback onSelect)
    : ctx_(ctx), totalSize_(0), cursorIndex_(-1), pageStart_(0),
      onSelect_(std::move(onSelect)) {
    if (ctx_) {
        totalSize_ = sekka_context_get_candidate_count(ctx_);
        // 選び直し中の選択インデックスにハイライトとページを合わせる（D-08）
        cursorIndex_ = sekka_context_get_candidate_index(ctx_);
        if (cursorIndex_ >= 0) {
            pageStart_ = (cursorIndex_ / pageSize_) * pageSize_;
        }
    }
    setPageable(this);
    setCursorMovable(this);
    loadCandidates();
}

void SekkaCandidateList::loadCandidates() {
    labels_.clear();
    candidates_.clear();

    if (!ctx_ || totalSize_ == 0) {
        return;
    }

    int count = std::min(pageSize_, totalSize_ - pageStart_);
    if (count <= 0) {
        return;
    }

    // TODO(D-115, GREEN未着手): 番号ラベルをまだ空にしていない。
    // ラベルを生成する（1-9, 0）
    for (int i = 0; i < count; ++i) {
        int labelNum = (i + 1) % 10;
        labels_.emplace_back(Text(std::to_string(labelNum) + ". "));
    }

    // libsekkaから候補を取得する
    std::vector<char *> rawCandidates(count, nullptr);
    int fetched = sekka_context_get_candidates(ctx_, rawCandidates.data(),
                                                count, pageStart_);

    for (int i = 0; i < fetched; ++i) {
        std::string text;
        if (rawCandidates[i]) {
            text = rawCandidates[i];
        }
        candidates_.emplace_back(
            std::make_unique<SekkaCandidateWord>(text, this, pageStart_ + i));
    }

    // 不足分を空候補で埋める
    for (int i = fetched; i < count; ++i) {
        candidates_.emplace_back(
            std::make_unique<SekkaCandidateWord>("", this, pageStart_ + i));
    }

    // 文字列を解放する
    sekka_free_candidate_list(rawCandidates.data(), fetched);
}

void SekkaCandidateList::selectAt(int /*absoluteIndex*/) {
    // TODO(D-116, GREEN未着手): まだlibsekkaを呼ばずコールバックも発火しない
    // （RED: クリック確定が効かないことをctestで確認するための空実装）。
}

const Text &SekkaCandidateList::label(int idx) const {
    return labels_.at(idx);
}

const CandidateWord &SekkaCandidateList::candidate(int idx) const {
    return *candidates_.at(idx);
}

int SekkaCandidateList::size() const {
    return static_cast<int>(candidates_.size());
}

int SekkaCandidateList::cursorIndex() const {
    if (cursorIndex_ < pageStart_ ||
        cursorIndex_ >= pageStart_ + size()) {
        return -1;
    }
    return cursorIndex_ - pageStart_;
}

CandidateLayoutHint SekkaCandidateList::layoutHint() const {
    return CandidateLayoutHint::Vertical;
}

void SekkaCandidateList::prevCandidate() {
    if (cursorIndex_ > 0) {
        cursorIndex_--;
        if (cursorIndex_ < pageStart_) {
            pageStart_ = std::max(0, pageStart_ - pageSize_);
            loadCandidates();
        }
    }
}

void SekkaCandidateList::nextCandidate() {
    if (cursorIndex_ < totalSize_ - 1) {
        cursorIndex_++;
        if (cursorIndex_ >= pageStart_ + pageSize_) {
            pageStart_ += pageSize_;
            loadCandidates();
        }
    }
}

bool SekkaCandidateList::hasPrev() const { return pageStart_ > 0; }

bool SekkaCandidateList::hasNext() const {
    return pageStart_ + pageSize_ < totalSize_;
}

void SekkaCandidateList::prev() {
    if (hasPrev()) {
        pageStart_ -= pageSize_;
        loadCandidates();
    }
}

void SekkaCandidateList::next() {
    if (hasNext()) {
        pageStart_ += pageSize_;
        loadCandidates();
    }
}

int SekkaCandidateList::totalPages() const {
    if (totalSize_ == 0) {
        return 0;
    }
    return (totalSize_ + pageSize_ - 1) / pageSize_;
}

int SekkaCandidateList::currentPage() const {
    return pageStart_ / pageSize_;
}

void SekkaCandidateList::setPage(int page) {
    int newStart = page * pageSize_;
    if (newStart >= 0 && newStart < totalSize_) {
        pageStart_ = newStart;
        loadCandidates();
    }
}

} // namespace fcitx
