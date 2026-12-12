#!/usr/bin/env bash
# Replay the monorepo commits that touched one subtree onto its public mirror branch.
#
# Usage: tools/mirror.sh <prefix> [--messages <dir>] [--push]   (options in any order)
#        tools/mirror.sh <prefix>                    # prepare only (no push)
#        tools/mirror.sh <prefix> --messages <dir>   # prepare with English messages
#        tools/mirror.sh <prefix> --messages <dir> --push
#
# The public history is "one English root commit + one commit per monorepo commit that
# touched the subtree". `git subtree split --onto` does not produce that: it rewrites the
# whole filtered history and ignores the existing root, so the mirror would suddenly grow
# every Japanese commit of the monorepo. This script replays commit by commit instead,
# keeping the original author name, email and author date.
#
# Messages: monorepo commit messages are Japanese, the public history is English. For each
# replayed commit, <dir>/<full monorepo commit SHA>.txt (when it exists) supplies the public
# message; otherwise the original message is used. Before anything is replayed, every
# commit to replay is checked: a commit without a message file whose original message
# (subject or body) holds any non-ASCII byte, or a commit whose message file is empty or
# whitespace only, stops the run. All such SHAs are printed, and pub/<prefix> and the
# mirror/<prefix> tag are left untouched.
#
# State it relies on:
#   pub/<prefix>     branch pointing at the current public head (the graft point)
#   mirror/<prefix>  tag pointing at the monorepo commit last published
set -euo pipefail

usage() {
    echo "usage: tools/mirror.sh <prefix> [--messages <dir>] [--push]" >&2
    exit 1
}

prefix=
push=
messages=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --push) push=--push ;;
        --messages)
            [ "$#" -ge 2 ] || usage
            messages=$2
            shift
            ;;
        -*) echo "unknown option: $1" >&2; usage ;;
        *)
            [ -z "$prefix" ] || usage
            prefix=$1
            ;;
    esac
    shift
done
[ -n "$prefix" ] || usage

case "$prefix" in
    libsekka) remote=libsekka-public ;;
    fcitx5-sekka) remote=fcitx5-sekka-public ;;
    windows-sekka) remote=windows-sekka-public ;;
    *) echo "unknown prefix: $prefix" >&2; exit 1 ;;
esac

if [ -n "$messages" ] && [ ! -d "$messages" ]; then
    echo "messages directory not found: $messages" >&2
    exit 1
fi

base="mirror/$prefix"
head=$(git rev-parse "pub/$prefix")
count=0

# A replay prepared by an earlier run without --push already sits on pub/<prefix>, but
# mirror/<prefix> only advances on push, so replaying $base..HEAD from the start would stack
# a second copy of every commit on top of it. Resume after the last monorepo commit whose
# subtree already matches pub/<prefix> instead.
commits=()
head_tree=$(git rev-parse "$head^{tree}")
for c in $(git rev-list --reverse "$base..HEAD" -- "$prefix"); do
    if [ "$(git rev-parse "$c:$prefix")" = "$head_tree" ]; then
        commits=()
    else
        commits+=("$c")
    fi
done

# Decide the message of every commit that will actually be replayed before replaying the
# first one, so that a bad message never leaves a half-replayed pub/<prefix> behind.
replay=()
bad=()
prev_tree=$head_tree
for c in "${commits[@]}"; do
    tree=$(git rev-parse "$c:$prefix")
    [ "$tree" = "$prev_tree" ] && continue   # no change inside the subtree
    prev_tree=$tree
    replay+=("$c")
    file="${messages:+$messages/$c.txt}"
    if [ -n "$file" ] && [ -f "$file" ]; then
        if [ -z "$(tr -d '[:space:]' < "$file")" ]; then
            bad+=("$c (message file is empty: $file)")
        fi
    elif [ -n "$(git log -1 --format=%B "$c" | LC_ALL=C tr -d '\000-\177')" ]; then
        bad+=("$c (non-ASCII message and no message file)")
    fi
done

if [ "${#bad[@]}" -gt 0 ]; then
    echo "$prefix: refusing to replay; give an English message in <dir>/<sha>.txt for:" >&2
    for b in "${bad[@]}"; do
        echo "  $b" >&2
    done
    echo "$prefix: nothing replayed (pub/$prefix stays at $(git rev-parse --short "$head"))" >&2
    exit 1
fi

for c in "${replay[@]}"; do
    tree=$(git rev-parse "$c:$prefix")
    file="${messages:+$messages/$c.txt}"
    if [ -n "$file" ] && [ -f "$file" ]; then
        msg_source=("cat" "$file")
    else
        msg_source=("git" "log" "-1" "--format=%B" "$c")
    fi
    # The author variables must prefix commit-tree itself: a prefix on the first command of a
    # pipeline only reaches that command.
    head=$(
        "${msg_source[@]}" |
            GIT_AUTHOR_NAME="$(git log -1 --format=%an "$c")" \
            GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae "$c")" \
            GIT_AUTHOR_DATE="$(git log -1 --format=%aI "$c")" \
            git commit-tree "$tree" -p "$head" -F -
    )
    count=$((count + 1))
    echo "  replayed $(git log -1 --format=%h "$c") -> $(git rev-parse --short "$head")"
done

if [ "$count" -eq 0 ]; then
    echo "$prefix: nothing new to replay (pub/$prefix stays at $(git rev-parse --short "$head"))"
else
    git branch -f "pub/$prefix" "$head"
    echo "$prefix: $count commit(s) replayed onto pub/$prefix ($(git rev-parse --short "$head"))"
fi

# The push is unconditional so that a replay prepared in an earlier run (or a mirror/<prefix>
# tag that was not advanced because the push failed) can still be sent.
if [ "$push" = "--push" ]; then
    git push "$remote" "pub/$prefix:refs/heads/master"
    git tag -f "mirror/$prefix" HEAD
    echo "$prefix: pushed and mirror/$prefix advanced to $(git rev-parse --short HEAD)"
else
    echo "$prefix: not pushed (pass --push). mirror/$prefix still at $(git rev-parse --short "$base")"
fi
