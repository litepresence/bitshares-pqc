#!/usr/bin/env bash
# Rescue-tag every local branch tip across all five repos before convergence.
# Tags: rescue/pre-convergence/<repo>/<branch>
set -euo pipefail

WS=/workspace
CORE=$WS/repos/bitshares-core
FC=$CORE/libraries/fc
JS=$WS/repos/bitshares-js
PY=$WS/repos/python-bitshares

evidence="$WS/build/convergence-baseline.json"
mkdir -p "$WS/build"

echo "{" > "$evidence"
echo "  \"generated\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"," >> "$evidence"
echo "  \"repos\": [" >> "$evidence"

tag_repo() {
  local repo="$1" name="$2"
  echo "=== $name ==="
  git -C "$repo" for-each-ref refs/heads --format='%(refname:short)' | while read -r branch; do
    local sha
    sha=$(git -C "$repo" rev-parse "$branch")
    local tag="rescue/pre-convergence/${name}/${branch}"
    # slash in branch names is fine for refs/tags
    git -C "$repo" tag -f "$tag" "$sha"
    echo "  tagged $branch -> $sha as $tag"
  done
}

first=1
emit_repo() {
  local name="$1" file="$2"
  if [ $first -eq 1 ]; then first=0; else echo "," >> "$evidence"; fi
  printf '    {"name":"%s","file":"%s"}' "$name" "$file" >> "$evidence"
}

emit_repo workspace "$WS"
tag_repo "$WS" workspace
emit_repo bitshares-core "$CORE"
tag_repo "$CORE" bitshares-core
emit_repo bitshares-fc "$FC"
tag_repo "$FC" bitshares-fc
emit_repo bitshares-js "$JS"
tag_repo "$JS" bitshares-js
emit_repo python-bitshares "$PY"
tag_repo "$PY" python-bitshares

echo "" >> "$evidence"
echo "  ]" >> "$evidence"
echo "}" >> "$evidence"
echo "done: $evidence"
