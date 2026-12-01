#!/usr/bin/env bash
# Both inputs must be local commit SHAs; inspect names, never run candidate code.
set -euo pipefail
base=${1:?missing base SHA}
head=${2:?missing head SHA}
git rev-parse --verify "$base^{commit}" >/dev/null
git rev-parse --verify "$head^{commit}" >/dev/null
touched=$(mktemp)
trap 'rm -f "$touched"' EXIT
git diff --no-ext-diff --no-renames --name-only -z "$base...$head" -- fixtures golden_tests .github >"$touched"
if [[ -s "$touched" ]]; then
  echo 'FAIL: the PR changes protected paths (.github/, fixtures/, or golden_tests/).'
  while IFS= read -r -d '' path; do printf '  %q\n' "$path"; done <"$touched"
  exit 1
fi
echo 'PASS: no protected paths changed.'
