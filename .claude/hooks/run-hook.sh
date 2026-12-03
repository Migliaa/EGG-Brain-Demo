#!/bin/sh
# Runs .claude/hooks/<name> with the project's virtualenv, on Windows (Scripts/) and POSIX (bin/).
# A linked worktree without its own .venv falls back to the .venv of the main checkout.
root="${CLAUDE_PROJECT_DIR:?CLAUDE_PROJECT_DIR is not set}"
shared="$(git -C "$root" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)/.."
for checkout in "$root" "$shared"; do
  for python in "$checkout/.venv/Scripts/python.exe" "$checkout/.venv/bin/python"; do
    if [ -x "$python" ]; then
      exec "$python" "$root/.claude/hooks/$1"
    fi
  done
done
echo "AEP hook $1 not run: no .venv found. Create it: python -m venv .venv" >&2
exit 1
