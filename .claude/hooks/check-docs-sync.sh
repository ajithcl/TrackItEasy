#!/usr/bin/env bash
# Stop hook: if code changed in the working tree but the architecture docs did not,
# block once and ask Claude to reconcile docs/ARCHITECTURE.md with the change.
# Re-prompts only when the code diff changes, so it never loops or nags.
input=$(cat)
[ "$(jq -r '.stop_hook_active // false' <<<"$input")" = "true" ] && exit 0
session=$(jq -r '.session_id // "default"' <<<"$input")

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0

changed=$( { git diff --name-only HEAD; git ls-files --others --exclude-standard; } 2>/dev/null | sort -u)
code=$(grep -E '\.py$|^Views/|^static/(js|css)/' <<<"$changed" | grep -v '^venv/')
[ -z "$code" ] && exit 0
grep -qE '^(docs/ARCHITECTURE\.md|CLAUDE\.md)$' <<<"$changed" && exit 0

# Fingerprint the current code diff; skip if we already prompted for this exact state.
fp=$( { git diff HEAD -- $code; for f in $code; do git ls-files --error-unmatch "$f" >/dev/null 2>&1 || cat "$f"; done; } 2>/dev/null | shasum | cut -d' ' -f1)
state="${TMPDIR:-/tmp}/trackiteasy-docsync-${session}"
[ -f "$state" ] && [ "$(cat "$state")" = "$fp" ] && exit 0
echo "$fp" > "$state"

files=$(paste -sd ' ' - <<<"$code")
jq -n --arg f "$files" '{decision: "block", reason: ("Code changed without a docs update (" + $f + "). Per CLAUDE.md, compare these changes with docs/ARCHITECTURE.md (checklist at its end) and the Running/Architecture sections of CLAUDE.md. Update anything now out of date, or tell the user explicitly that no documentation change is needed.")}'
