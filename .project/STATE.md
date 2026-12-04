---
pipeline: gsd-path/v2
project: sekka-fcitx5
milestone: release-prep-0-12-0
phase: plan
                    # inspect only for brownfield; greenfield starts at define
                    # roadmap only in program flow (CHARTER.md exists)
status: done
branch: gsd-path/M018
                    # the router rebinds before any next-milestone file change
                    # the bound branch is never main; ship integrates it there
archive: null
integration_default: pull-request
integration: pull-request
integration_source: default
default_branch: master # origin default branch; initialization records it once, nothing changes it
---

# Project State

One file, always current. The router reads this first; every phase updates
it on completion. If this file and the artifacts disagree, the artifacts win
— fix this file.

## Log

<!-- append one line per transition: date, phase, event -->
- 2026-11-11 — inspect — project initialized
- 2026-11-11 — inspect — router bound initial milestone
- 2026-11-11 — inspect — inspection artifacts passed
- 2026-11-11 — define — definition started
- 2026-11-25 — define — milestone intent approved
- 2026-11-25 — define — integration default set to pull-request
- 2026-11-25 — research — research started
- 2026-11-25 — research — research complete: manifest .project/research/RESEARCH.md; dispatched domain, stack, pitfalls; skipped similar; 3 questions
- 2026-11-25 — decide — decision synthesis started
- 2026-11-25 — decide — decision synthesis validated: .project/research/SYNTHESIS.md (9 decisions; D1 (a), D2 (b) ruled by user)
- 2026-11-25 — plan — planning started
- 2026-11-25 — plan — plan approved
- 2026-11-25 — build — build started
- 2026-11-25 — ship — build done; final review pending
- 2026-11-25 — ship — final gate passed; shipping approval pending
- 2026-11-25 — shipped — archive preflight passed; shipment recorded
- 2026-11-26 — inspect — next milestone bound: gsd-path/M002 at base 4dd6b58db41b54b3706fd081910153c07cabd7b7; previous archive .project/archive/001-double-caps-and-cleanup, ship 599e9f4b0de6ec91a43004cce48fd7ab3a748241, integration 4dd6b58db41b54b3706fd081910153c07cabd7b7 (pull-request), build branch gsd-path/M001
- 2026-11-26 — inspect — inspection artifacts passed
- 2026-11-26 — define — definition started
- 2026-11-26 — define — milestone intent approved
- 2026-11-26 — plan — planning started
- 2026-11-26 — plan — plan approved
- 2026-11-26 — build — build started
- 2026-11-26 — ship — build done; final review pending
- 2026-11-26 — ship — final gate passed; shipping approval pending
- 2026-11-26 — shipped — archive preflight passed; shipment recorded
- 2026-11-27 — inspect — next milestone bound: gsd-path/M003 at base cb44cffd9ef74dfb256e71ae2c78fce5ac650a24; previous archive .project/archive/002-release-0-7-0-prep, ship 6744c4f331ca0e20716404b2d2dacf6799288b29, integration cb44cffd9ef74dfb256e71ae2c78fce5ac650a24 (pull-request), build branch gsd-path/M002
- 2026-11-27 — inspect — inspection artifacts passed
- 2026-11-27 — define — definition started
- 2026-11-27 — define — milestone intent approved
- 2026-11-27 — research — research started
- 2026-11-27 — research — research complete: manifest .project/research/RESEARCH.md; dispatched stack, pitfalls; skipped domain, similar; 2 questions
- 2026-11-27 — decide — decision synthesis started
- 2026-11-28 — decide — decision synthesis validated: .project/research/SYNTHESIS.md (7 decisions; Q1 (a) ruled by user)
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M004 at base 07431668c5e59d4fe671e3418094605b61159d51; previous archive .project/archive/003-stability-and-ci, ship b186b216311fbead28329ecf6ec2bbda500bc445, integration 07431668c5e59d4fe671e3418094605b61159d51 (pull-request), build branch gsd-path/M003
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M005 at base c8bcb83d5931cbe0e0d35570ccf06b6ab3a1593b; previous archive .project/archive/004-registration-cursor, ship 3ed47c161f06d664ff5b98d05b02b5697fc3312b, integration c8bcb83d5931cbe0e0d35570ccf06b6ab3a1593b (pull-request), build branch gsd-path/M004
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — build — T001 blocked: SC1 の打鍵例 cho> は ちょ> になり M9 と両立しない。ユーザーの裁定「Q1: (a)」: 例を chou> に直す（intent correction）
- 2026-11-28 — define — build intent corrections requested
- 2026-11-28 — define — build recovery: {"base": "0eb9e976e5425b66f4e2f817de87ecd0bbbf3bb2", "branch": "gsd-path/M005", "kind": "define", "source": "build"}
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — build — T001 blocked: E7 の例（彼の・牝）・SC2 の nihon・E8 の BackSpace の戻り先が辞書と今の挙動に合わない。ユーザーの裁定「Q2: (a)」: 例を直す（intent correction C2）
- 2026-11-28 — define — build intent corrections requested
- 2026-11-28 — define — build recovery: {"base": "519c17583342347805278e54ce9e36be5bcc55b7", "branch": "gsd-path/M005", "kind": "define", "source": "build"}
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M006 at base 9ffeca26bc3e44a14844446c618a8c9adf0c7b78; previous archive .project/archive/005-affix-input, ship 28e71b2b8ec343776ec7ac9c91f1265fe416d07f, integration 9ffeca26bc3e44a14844446c618a8c9adf0c7b78 (pull-request), build branch gsd-path/M005
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M007 at base f1a7854c6f761590e07e0d8cfa85231f3b64484a; previous archive .project/archive/006-release-0-7-1, ship baf70c3eb3fe4400683a9340ab0e8c95643e950f, integration f1a7854c6f761590e07e0d8cfa85231f3b64484a (pull-request), build branch gsd-path/M006
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M008 at base 75a8edcdaae1a0c7db65744a75938d6c3b6cea92; previous archive .project/archive/007-registration-cursor-after-convert, ship 800041e98d6d782ee8363ebd6074147ed8fa080c, integration 75a8edcdaae1a0c7db65744a75938d6c3b6cea92 (pull-request), build branch gsd-path/M007
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan gate failed: SC1 が2つの surface（入力・登録ポップアップ）で共有されている
- 2026-11-28 — plan — planning resumed
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M009 at base 893f7422a9407e473013c2c0951682e7292ef1e8; previous archive .project/archive/008-staged-kana-switch-and-space, ship 1e82a29ecfa19f5a80d84c126ad7ba13bc5d93f9, integration 893f7422a9407e473013c2c0951682e7292ef1e8 (pull-request), build branch gsd-path/M008
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-28 — plan — plan approved
- 2026-11-28 — build — build started
- 2026-11-28 — ship — build done; final review pending
- 2026-11-28 — ship — final gate passed; shipping approval pending
- 2026-11-28 — shipped — archive preflight passed; shipment recorded
- 2026-11-28 — inspect — next milestone bound: gsd-path/M010 at base dbed14a3ba6b320266f823f46941467528243b30; previous archive .project/archive/009-ci-rust-toolchain-pin, ship f784a9ec216f8c051f9c58b652fc2f28d2a3df33, integration dbed14a3ba6b320266f823f46941467528243b30 (pull-request), build branch gsd-path/M009
- 2026-11-28 — inspect — inspection artifacts passed
- 2026-11-28 — define — definition started
- 2026-11-28 — define — milestone intent approved
- 2026-11-28 — plan — planning started
- 2026-11-29 — plan — plan approved
- 2026-11-29 — build — build started
- 2026-11-29 — build — T002 blocked: SC4 vs SC5 at e2e/test_config_trigger_key.py:117; user ruling: 1: test_config_trigger_key.py:117 の期待集合に SandS・StickyShiftKey を足すのを SC4 の例外として認める
- 2026-11-29 — define — build intent corrections requested
- 2026-11-29 — define — build recovery: {"base": "81376081dc91623a6c3369c261018578187345a9", "branch": "gsd-path/M010", "kind": "define", "source": "build"}
- 2026-11-29 — define — milestone intent approved
- 2026-11-29 — plan — planning started
- 2026-11-29 — plan — plan approved
- 2026-11-29 — build — build started
- 2026-11-29 — ship — build done; final review pending
- 2026-11-29 — ship — final gate passed; shipping approval pending
- 2026-11-29 — shipped — archive preflight passed; shipment recorded
- 2026-11-29 — inspect — next milestone bound: base 0cec663d120dd6a73d6bea64bdf040ed1e5de632, integration 0cec663d120dd6a73d6bea64bdf040ed1e5de632 (previous: .project/archive/010-sands-sticky-shift, ship f971697d1aba3e6d4d7f23e99a48de29141cda07, gsd-path/M010)
- 2026-11-29 — inspect — inspection artifacts passed
- 2026-11-29 — define — definition started
- 2026-11-29 — define — milestone intent approved
- 2026-11-29 — plan — planning started
- 2026-11-29 — plan — plan approved
- 2026-11-29 — build — build started
- 2026-11-29 — ship — build done; final review pending
- 2026-11-29 — ship — final gate passed; shipping approval pending
- 2026-11-29 — shipped — archive preflight passed; shipment recorded
- 2026-11-29 — inspect — next milestone bound: gsd-path/M012 at base 1920540e52c3f2dd5e2205019e29c25e30b83db1; previous M011 ship 8860993fe8e1df7202b38747ae02d5c7dab0b977 integrated at 1920540e52c3f2dd5e2205019e29c25e30b83db1 (PR #11, tag milestone/011-version-0-8-0), archive .project/archive/011-version-0-8-0
- 2026-11-29 — inspect — inspection artifacts passed
- 2026-11-29 — define — definition started
- 2026-11-29 — define — milestone intent approved
- 2026-11-29 — plan — planning started
- 2026-11-29 — plan — plan approved
- 2026-11-29 — build — build started
- 2026-11-29 — ship — build done; final review pending
- 2026-11-29 — ship — final gate passed; shipping approval pending
- 2026-11-29 — shipped — archive preflight passed; shipment recorded
- 2026-11-29 — inspect — next milestone bound: gsd-path/M013 at base 830e9d60e2eaac867fc804be7b6377ba3b6a9040; previous M012 ship a15fbf59a9f6013713c172570eae73d68bad0d48 integrated at 830e9d60e2eaac867fc804be7b6377ba3b6a9040 (PR #12, tag milestone/012-skk-hint-narrowing), archive .project/archive/012-skk-hint-narrowing
- 2026-11-29 — inspect — inspection artifacts passed
- 2026-11-29 — define — definition started
- 2026-11-29 — define — milestone intent approved
- 2026-11-29 — plan — planning started
- 2026-11-29 — plan — plan approved
- 2026-11-29 — build — build started
- 2026-11-29 — build — plan defect repaired: T002 files += e2e/test_uppercase_rescue.py (NEEDS-ORCHESTRATOR answered from INTENT SC7); attempt 1 work saved and T002 returned to pending
- 2026-11-29 — ship — build done; final review pending
- 2026-11-29 — ship — final gate passed; shipping approval pending
- 2026-11-29 — shipped — archive preflight passed; shipment recorded
- 2026-11-29 — inspect — next milestone bound: gsd-path/M014 at base 950fadf67de578df4ed6fd5cdf5aef4390938872; previous M013 ship 001b89e2cd3cf8215fd0c5acae31b7dcdbd0f28e integrated at 950fadf67de578df4ed6fd5cdf5aef4390938872 (PR #13, tag milestone/013-candidate-window-paging), archive .project/archive/013-candidate-window-paging
- 2026-11-29 — inspect — inspection artifacts passed
- 2026-11-29 — define — definition started
- 2026-11-30 — define — milestone intent approved
- 2026-11-30 — research — research started
- 2026-11-30 — research — research complete: manifest .project/research/RESEARCH.md; dispatched domain, stack, pitfalls; skipped similar; 2 questions
- 2026-11-30 — decide — decision synthesis started
- 2026-11-30 — decide — decision synthesis validated: .project/research/SYNTHESIS.md (6 decisions; no NEEDS-USER)
- 2026-11-30 — plan — planning started
- 2026-11-30 — plan — plan approved
- 2026-11-30 — build — build started
- 2026-11-30 — ship — build done; final review pending
- 2026-11-30 — ship — final gate passed; shipping approval pending
- 2026-11-30 — shipped — archive preflight passed; shipment recorded
- 2026-12-03 — inspect — next milestone bound: base 9f597a2eec51f4e2e9293ee3e7edf98549cc0913, integration 9f597a2eec51f4e2e9293ee3e7edf98549cc0913 (previous archive .project/archive/014-fuzzy-completion-ranking, ship b999218, branch gsd-path/M014); Windows版 program (097f44f) cancelled by user, kept on local branch windows-sekka-plan
- 2026-12-03 — inspect — inspection artifacts passed
- 2026-12-03 — define — definition started
- 2026-12-03 — define — milestone intent approved
- 2026-12-03 — plan — planning started
- 2026-12-03 — plan — plan approved
- 2026-12-03 — build — build started
- 2026-12-03 — ship — build done; final review pending
- 2026-12-03 — ship — final gate passed; shipping approval pending
- 2026-12-03 — shipped — archive preflight passed; shipment recorded
- 2026-12-03 — inspect — next milestone bound: base e186de39874a20366215055d96437e553974f64c, integration e186de39874a20366215055d96437e553974f64c (previous archive .project/archive/015-version-0-11-0, ship 884769e, branch gsd-path/M015)
- 2026-12-03 — inspect — inspection artifacts passed
- 2026-12-03 — define — definition started
- 2026-12-03 — define — milestone intent approved
- 2026-12-03 — research — research started
- 2026-12-03 — research — research complete: .project/research/RESEARCH.md; dispatched domain, stack, pitfalls, similar; skipped none; 5 questions
- 2026-12-03 — decide — decision synthesis started
- 2026-12-03 — decide — decision synthesis complete: .project/research/SYNTHESIS.md (14 decisions, 3 user rulings recorded, INTENT C5-C7)
- 2026-12-03 — plan — planning started
- 2026-12-03 — plan — plan approved
- 2026-12-03 — build — build started
- 2026-12-04 — build — T003 が既存の不具合を報告: fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32-33 の SEKKA_SKKJISYO_SHA256 の set() に CACHE が無く説明文が EXPECTED_HASH に混ざり -DSEKKA_BUILD_DICT=ON の取得が必ず失敗する。ユーザーの裁定「2. (a)」: M016 で直す task を足す
- 2026-12-04 — plan — build plan repair requested
- 2026-12-04 — plan — build recovery: {"base": "764f25746280aca0f2d9a1c12ba4764a3a950e1f", "branch": "gsd-path/M016", "kind": "plan", "source": "build"}
- 2026-12-04 — plan — plan approved
- 2026-12-04 — build — build started
- 2026-12-04 — ship — build done; final review pending
- 2026-12-04 — ship — final gate passed; shipping approval pending
- 2026-12-04 — shipped — archive preflight passed; shipment recorded
- 2026-12-04 — inspect — next milestone bound: base fb8e39b8855db53e256b0ce5b0f45c0bc36bbe3a; previous archive .project/archive/016-release-binaries, ship 97adbeedaac4af02f7b6720d24e45d5722f20450, integration fb8e39b8855db53e256b0ce5b0f45c0bc36bbe3a, branch gsd-path/M016
- 2026-12-04 — inspect — inspection artifacts passed
- 2026-12-04 — define — define started (brownfield)
- 2026-12-04 — define — milestone intent approved
- 2026-12-04 — plan — planning started
- 2026-12-04 — plan — plan approved
- 2026-12-04 — build — build started
- 2026-12-04 — ship — build done; final review pending
- 2026-12-04 — ship — final gate passed; shipping approval pending
- 2026-12-04 — shipped — archive preflight passed; shipment recorded
- 2026-12-04 — inspect — next milestone bound: base 367335dfd1f3f58070536f82555a7f0838bb41df; previous archive .project/archive/017-version-0-12-0, ship f6cdcb2f02ef9c6cfb011f09bbea84f9ebb8c197, integration 367335dfd1f3f58070536f82555a7f0838bb41df, branch gsd-path/M017
- 2026-12-04 — inspect — inspection artifacts passed
- 2026-12-04 — define — define started (brownfield)
- 2026-12-04 — define — milestone intent approved
- 2026-12-04 — plan — planning started
- 2026-12-04 — plan — plan approved
