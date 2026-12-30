#!/usr/bin/env bash
# push-all.sh - publish the BTS-PQ-1 work to the litepresence forks.
# Run from the project directory (the one holding AGENTS.md and repos/).
# Pushes through the pre-authenticated Git proxy at http://github-git-auth:8084/.
# The proxy embeds credentials; this script reads no token, no PAT.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$WORKSPACE_ROOT" || exit 1

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

PROXY="http://github-git-auth:8084"

FAILED=0
PUSHED=()

push_repo() {
    local dir="$1" slug="$2" lbranch="$3" rbranch="$4" label="$5"

    echo -e "\n${YELLOW}=== ${label} ===${NC}"

    if [[ ! -d "$WORKSPACE_ROOT/$dir/.git" ]]; then
        echo -e "${RED}no git repo at $dir${NC}"
        FAILED=1
        return 1
    fi

    if ! git -C "$WORKSPACE_ROOT/$dir" rev-parse --verify --quiet "refs/heads/$lbranch" >/dev/null; then
        lbranch="$(git -C "$WORKSPACE_ROOT/$dir" rev-parse --abbrev-ref HEAD)"
        echo -e "${YELLOW}branch fallback: using current HEAD ($lbranch)${NC}"
    fi

    local url="${PROXY}/litepresence/${slug}.git"
    local flags=()
    [[ $FORCE -eq 1 ]] && flags+=(--force)

    echo "pushing $lbranch -> litepresence/${slug}:$rbranch"
    if git -C "$WORKSPACE_ROOT/$dir" -c credential.helper= push "${flags[@]}" "$url" "$lbranch:refs/heads/$rbranch"; then
        echo -e "${GREEN}ok: $label${NC}"
        PUSHED+=("$label -> litepresence/${slug}#${rbranch}")
    else
        echo -e "${RED}failed: $label${NC}"
        FAILED=1
    fi
}

echo -e "${GREEN}=== publishing to litepresence forks ===${NC}"

# All repos now have local post-quantum-bitshares branch that matches remote
push_repo repos/bitshares-core  bitshares-core     post-quantum-bitshares post-quantum-bitshares bitshares-core
push_repo repos/bitshares-js    bitsharesjs        post-quantum-bitshares post-quantum-bitshares bitshares-js
push_repo repos/python-bitshares python-bitshares  post-quantum-bitshares post-quantum-bitshares python-bitshares
push_repo repos/bitshares-fc    bitshares-fc       post-quantum-bitshares post-quantum-bitshares bitshares-fc

# Workspace root: AGENTS.md, skills/, tooling/, docs/, GOVERNANCE.md.
echo -e "\n${YELLOW}=== workspace root (bitshares-pqc) ===${NC}"
wurl="${PROXY}/litepresence/bitshares-pqc.git"
wflags=()
[[ $FORCE -eq 1 ]] && wflags+=(--force)
if git -C "$WORKSPACE_ROOT" -c credential.helper= push "${wflags[@]}" "$wurl" "HEAD:refs/heads/master"; then
    echo -e "${GREEN}ok: workspace root${NC}"
    PUSHED+=("workspace -> litepresence/bitshares-pqc#master")
else
    echo -e "${RED}failed: workspace root${NC}"
    FAILED=1
fi

echo -e "\n${GREEN}=== summary ===${NC}"
for line in "${PUSHED[@]:-}"; do
    [[ -n "$line" ]] && echo "  $line"
done

[[ $FAILED -eq 0 ]] && { echo -e "${GREEN}all targets published${NC}"; exit 0; }
echo -e "${RED}some targets failed.${NC}"
echo "Re-run with --force if 'fetch first' or 'non-fast-forward'"
exit 1
