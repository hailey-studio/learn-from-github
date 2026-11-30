#!/usr/bin/env bash
# Keep one GitHub issue per workflow that tracks whether its last scheduled run worked.
#
#   report-run.sh failure "<workflow name>"   → open an issue (or comment on the open one) with a link to the run
#   report-run.sh success "<workflow name>"   → close that issue again, if one is open
#
# Needs: gh CLI, GH_TOKEN with issues:write, and the standard GITHUB_* env vars Actions provides.
set -euo pipefail

status="${1:?usage: report-run.sh failure|success <workflow name>}"
workflow="${2:?usage: report-run.sh failure|success <workflow name>}"
label="automation-failure"
title="⚠️ ${workflow} workflow failed"
run_url="${GITHUB_SERVER_URL:-https://github.com}/${GITHUB_REPOSITORY:?}/actions/runs/${GITHUB_RUN_ID:?}"

existing="$(gh issue list --repo "$GITHUB_REPOSITORY" --state open --label "$label" --search "in:title \"$title\"" \
  --json number --jq '.[0].number // empty' 2>/dev/null || true)"

if [ "$status" = "failure" ]; then
  body="The **${workflow}** workflow failed on $(date -u '+%Y-%m-%d %H:%M UTC').

- Run log: ${run_url}
- Until it is fixed the website keeps showing the last good week, and no email goes out.
- Re-run it from **Actions → ${workflow} → Run workflow** once the cause is fixed. This issue closes itself after the next successful run."
  if [ -n "$existing" ]; then
    gh issue comment "$existing" --repo "$GITHUB_REPOSITORY" --body "Failed again: ${run_url}"
    echo "commented on #$existing"
  else
    gh label create "$label" --repo "$GITHUB_REPOSITORY" --color B60205 \
      --description "A scheduled workflow failed" 2>/dev/null || true
    gh issue create --repo "$GITHUB_REPOSITORY" --title "$title" --label "$label" --body "$body"
  fi
elif [ "$status" = "success" ]; then
  if [ -n "$existing" ]; then
    gh issue close "$existing" --repo "$GITHUB_REPOSITORY" --comment "Fixed — this run succeeded: ${run_url}"
    echo "closed #$existing"
  else
    echo "nothing to close"
  fi
else
  echo "unknown status: $status" >&2
  exit 2
fi
