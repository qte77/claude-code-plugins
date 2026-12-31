#!/usr/bin/env bash
# Regression check for statusline.sh: the context label, hostile input, field splitting and the
# opt-in world clock. Usage: statusline-test.sh <statusline.sh> <statusline-json-structure.json>
set -uo pipefail
script=$(realpath "$1") sample=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HOME="$work/home"; mkdir -p "$HOME/.claude"   # no ~/.claude/world-clock unless a test writes one
unset CC_WORLD_CLOCK CLAUDE_AUTOCOMPACT_PCT_OVERRIDE CLAUDE_CODE_AUTO_COMPACT_WINDOW
pass=0 fail=0
has() { if [[ "$2" == *"$3"* ]]; then echo "PASS $1"; pass=$((pass+1)); else echo "FAIL $1: got [$2] want [$3]"; fail=$((fail+1)); fi; }
hasnt() { if [[ "$2" != *"$3"* ]]; then echo "PASS $1"; pass=$((pass+1)); else echo "FAIL $1: got [$2]"; fail=$((fail+1)); fi; }
no_file() { if [[ ! -e "$2" ]]; then echo "PASS $1"; pass=$((pass+1)); else echo "FAIL $1: $2 exists"; fail=$((fail+1)); fi; }
# Run outside any git repo so the branch field is empty and stable
render() { (cd "$work" && bash "$script"); }
# The sample JSON with one jq edit applied
sample_with() { jq "$1" "$sample"; }

# The sample uses 2000 + 15000 + 48000 of a 200000 window: 32.5% used, 68% remaining (rounded)
out=$(CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50 render < "$sample")
has "context label shows used share and compact point from the override" "$out" "ctx:32% used·compact@50%"
hasnt "no imminent marker with 18% usable left" "$out" "compact@50%!"

out=$(sample_with 'del(.context_window.current_usage) | .context_window.remaining_percentage = 52' \
    | CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50 render)
has "imminent marker when at most 3% usable is left" "$out" "48% used·compact@50%!"

out=$(render < "$sample")
has "without a window or override, compaction is about 33K tokens below a 200K window" "$out" "compact@84%"

# The auto-compact window: compaction about 33K tokens below the smaller of the window and the
# model's context window; the window is at least 100K and accepts k/M suffixes
one_m=$(sample_with '.context_window.context_window_size = 1000000')
out=$(render <<< "$one_m")
has "a native 1M window compacts at about 967K" "$out" "compact@97%"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000 render <<< "$one_m")
has "a 200K window on a 1M model compacts at about 167K" "$out" "compact@17%"
hasnt "no imminent marker with half the window free" "$out" "compact@17%!"
has "free space counts against the window, not the 1M context" "$out" $'\e[0;32mctx:'
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=500k render <<< "$one_m")
has "a k suffix reads as thousands" "$out" "compact@47%"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=1M render <<< "$one_m")
has "an M suffix reads as millions" "$out" "compact@97%"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=2000000 render <<< "$one_m")
has "a window above the model's context is capped" "$out" "compact@97%"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000 render <<< "$one_m")
has "a window below 100K is raised to the 100K minimum" "$out" "compact@7%"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000 CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50 render <<< "$one_m")
has "the override is a share of the window, so the pair compacts at 100K" "$out" "compact@10%"
out=$(CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=0 render < "$sample")
has "an override outside the documented 1-100 is ignored" "$out" "compact@84%"

# Values reach awk only as data: a hostile value must never run, and is treated as absent.
# The payloads have no spaces, so they cannot be broken up by a whitespace split before awk sees them
marker="$work/pwned-env"
out=$(CLAUDE_AUTOCOMPACT_PCT_OVERRIDE="0;system(\"id>$marker\")" render < "$sample")
no_file "a hostile CLAUDE_AUTOCOMPACT_PCT_OVERRIDE never runs" "$marker"
has "a non-numeric override falls back to the default buffer" "$out" "compact@84%"
marker="$work/pwned-window"
out=$(CLAUDE_CODE_AUTO_COMPACT_WINDOW="0;system(\"id>$marker\")" render < "$sample")
no_file "a hostile CLAUDE_CODE_AUTO_COMPACT_WINDOW never runs" "$marker"
has "a non-numeric window is ignored" "$out" "compact@84%"
marker="$work/pwned-json"
out=$(sample_with "del(.context_window.current_usage) | .context_window.remaining_percentage = \"1;system(\\\"id>$marker\\\")\"" \
    | render)
no_file "a hostile remaining_percentage never runs" "$marker"
has "a non-numeric remaining_percentage reads as 100% free" "$out" "ctx:0% used"

# Only a tab splits fields: a space in the directory name must not shift the fields after it
out=$(sample_with '.workspace.current_dir = "/tmp/my project dir" | .model.id = "model-x"' | render)
has "directory name with spaces is shown whole" "$out" "dir:my project dir"
has "fields after a spaced value are not shifted" "$out" "model:model-x"
out=$(sample_with '.model.id = "a\u001b[31mb"' | render)
hasnt "control characters inside a value are scrubbed" "$out" $'a\e[31mb'

# A zero context_window_size next to current_usage must not stop jq (divide by zero), which would blank every field read from the JSON
err="$work/zero-window.err"
out=$(sample_with '.context_window.context_window_size = 0 | .model.id = "model-z"' | render 2> "$err")
has "a zero window size counts against the 200K default" "$out" "ctx:32% used·compact@84%"
has "a zero window size keeps the other fields" "$out" "model:model-z"
has "a zero window size writes nothing to stderr" "[$(cat "$err")]" "[]"
out=$(sample_with '.context_window.context_window_size = -5' | render)
has "a negative window size counts against the 200K default" "$out" "ctx:32% used·compact@84%"

# World clock: unchanged behaviour (env var, then the ~/.claude/world-clock file)
out=$(CC_WORLD_CLOCK="UTC=Z,Not/AZone" render < "$sample")
has "world clock renders a labelled zone" "$out" "clocks: Z:"
has "world clock marks an unknown zone" "$out" "?Not/AZone"
out=$(render < "$sample")
hasnt "world clock is off by default" "$out" "clocks:"
echo "UTC" > "$HOME/.claude/world-clock"
out=$(render < "$sample")
has "world clock file is the fallback" "$out" "clocks: UTC:"

echo "passed $pass, failed $fail"
[[ $fail -eq 0 ]]
