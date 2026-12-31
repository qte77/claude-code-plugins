#!/usr/bin/env bash
# Regression check for python-dev's SessionStart hook: the Dependabot scaffold goes only into repos
# marked `python` in .scaffold that have no Dependabot config yet, under either file name. The deployed
# config names the uv ecosystem, and every action in the deployed workflows is pinned to a commit SHA.
# Usage: setup-python-dev-test.sh <plugin dir>, e.g. setup-python-dev-test.sh plugins/python-dev
set -uo pipefail
plugin=$(realpath "$1")
script="$plugin/hooks/scripts/setup-python-dev.sh"
template="$plugin/scaffold/workflows/dependabot.yaml"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export CLAUDE_PLUGIN_ROOT="$plugin"
pass=0 fail=0
ok() { if eval "$2"; then echo "PASS $1"; pass=$((pass+1)); else echo "FAIL $1"; fail=$((fail+1)); fi; }

# A project folder with .scaffold set to $2 and, if $3 is given, its own Dependabot config of that name
project() {
  local d="$work/$1"; mkdir -p "$d/.github"
  echo "$2" > "$d/.scaffold"
  [ -z "${3:-}" ] || echo "own config" > "$d/.github/$3"
  echo "$d"
}
run_hook() { (cd "$1" && bash "$script" > "$1/hook.out" 2>&1); }
# A step's action as a plain or quoted key, also inside a flow mapping: `uses:`, `"uses":`,
# `- { name: x, uses: ... }`. A flow-style step can't carry the version comment, so it always fails the check.
uses() { grep -rhE '(^[ -]*|[{,] *)(uses|"uses"|'\''uses'\'') *:' "$1/.github/workflows"; }
configs() { (cd "$1" && find . -name 'dependabot.y*ml' | sort | tr '\n' ' '); }

d=$(project none python); run_hook "$d"; rc=$?
ok "no config: exit 0 and the template is deployed outside workflows/" \
  "[ $rc = 0 ] && [ \"\$(configs '$d')\" = './.github/dependabot.yaml ' ] && cmp -s '$d/.github/dependabot.yaml' '$template'"
ok "deployed config: names the uv ecosystem, not pip" \
  "grep -q 'package-ecosystem: \"uv\"' '$d/.github/dependabot.yaml' && ! grep -q 'package-ecosystem: \"pip\"' '$d/.github/dependabot.yaml'"
ok "deployed workflows: every action has a full commit SHA and a version comment" \
  "[ -n \"\$(uses '$d')\" ] && [ -z \"\$(uses '$d' | grep -vE '@[0-9a-f]{40} # v[0-9]+(\.[0-9]+)*\$')\" ]"

for name in dependabot.yaml dependabot.yml; do
  d=$(project "has-$name" python "$name"); run_hook "$d"; rc=$?
  ok "existing $name: exit 0, kept as it is, no second config" \
    "[ $rc = 0 ] && [ \"\$(configs '$d')\" = './.github/$name ' ] && [ \"\$(cat '$d/.github/$name')\" = 'own config' ]"
  ok "existing $name: the rest of the scaffold is still deployed" "[ -f '$d/.github/workflows/pytest.yaml' ]"
done

d=$(project other typescript); run_hook "$d"; rc=$?
ok "other project type: exit 0 and no config" "[ $rc = 0 ] && [ -z \"\$(configs '$d')\" ]"

echo "$pass passed, $fail failed"
[ "$fail" = 0 ]
