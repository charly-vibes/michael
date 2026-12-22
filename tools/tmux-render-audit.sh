#!/usr/bin/env bash
# tmux-render-audit — capture the DRAWN status bar through a real pty client
# and assert the michael structure renders without leaks.
#
# Textual checks (display -p, bench/test_tmux.py) can pass while the drawn
# bar is broken: conditional branches are re-expanded as formats at draw
# time, which mangles inline styles there (observed: 'bold]' leaking before
# the key-table badge). This tool is the render-level oracle:
#   - idle:     no literal 'bold]' / style fragments, badge hidden
#   - pressed:  non-root key table renders as plain text (no leak)
#
# Runs against the DEFAULT tmux server in a dedicated audit session
# (key-table switches are client-scoped, your client is untouched).
# Usage: tools/tmux-render-audit.sh
set -euo pipefail

SESSION=mikaudit
BIN_DIR=$(mktemp -d)
trap 'tmux kill-session -t "$SESSION" 2>/dev/null || true; rm -rf "$BIN_DIR"' EXIT

DIR=$(cd "$(dirname "$0")/.." && pwd)
STRUCTURE="$DIR/out/tmux/michael-structure.tmux"
PALETTE="$DIR/out/tmux/michael-dark.tmux"
[ -f "$STRUCTURE" ] || { echo "run just build first" >&2; exit 1; }

capture() { # $1 = output file
  TERM=xterm-256color script -qec "tmux attach -t $SESSION" /dev/null > "$1" &
  echo $!
}

# dedicated session; setsid keeps the pane alive where children get reaped
tmux new-session -d -s "$SESSION" -x 160 -y 8 "setsid --wait sleep 300" 2>/dev/null \
  || { echo "default tmux server unreachable" >&2; exit 1; }
tmux set-option -t "$SESSION" remain-on-exit on 2>/dev/null || true
tmux source-file "$STRUCTURE"
tmux source-file "$PALETTE"

# --- idle ---
CPID=$(capture "$BIN_DIR/idle.bin")
sleep 1.2
kill "$CPID" 2>/dev/null || true; wait "$CPID" 2>/dev/null || true

# --- pressed: switch THIS audit client's key table (client-scoped) ---
CPID=$(capture "$BIN_DIR/press.bin")
sleep 1.2
CLIENT=$(tmux list-clients -t "$SESSION" -F '#{client_name}' | head -1)
tmux switch-client -c "$CLIENT" -T prefix
sleep 1.2
kill "$CPID" 2>/dev/null || true; wait "$CPID" 2>/dev/null || true

fail=0
for f in idle press; do
  if grep -aq 'bold]' "$BIN_DIR/$f.bin" || grep -aq 'fg=' "$BIN_DIR/$f.bin"; then
    echo "FAIL: style fragments leaked into the drawn bar ($f)" >&2
    fail=1
  fi
done
if grep -aq ' prefix ' "$BIN_DIR/idle.bin"; then
  echo "FAIL: key-table badge visible at idle (root table)" >&2
  fail=1
fi
grep -aq ' prefix ' "$BIN_DIR/press.bin" \
  && echo "ok: badge renders when pressed" \
  || { echo "FAIL: badge missing when pressed" >&2; fail=1; }
[ "$fail" = 0 ] && echo "ok: no style leaks in drawn bar"
exit $fail
