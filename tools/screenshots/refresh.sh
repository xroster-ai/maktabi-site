#!/usr/bin/env bash
# Refresh every screenshot of maktabi.org in one command (see README.md in this folder).
#
#   tools/screenshots/refresh.sh [--src /home/claude/maktabi] [--ref release-0.3.2] [--only law-today,law-ai] [--keep]
#
# 1. exports the Law source at --ref (git archive) into a throw-away folder under /tmp (the clone is not touched);
# 2. Python venv for the server (uv, from the source's requirements.txt) and one for Playwright, both under /tmp;
# 3. law_prepare.py: invented firm + tools/seed_demo.py + an « Analyse IA » made with a stubbed provider;
# 4. starts the server on a free loopback port, runs capture.py, stops the server;
# 5. writes assets/screens/*.webp and assets/screens/screens.json in this repository.
# Nothing is installed in this repository; nothing leaves this computer except package downloads (PyPI).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SITE="$(cd "$HERE/../.." && pwd)"
SRC_REPO=/home/claude/maktabi
REF=release-0.3.2
ONLY=""
KEEP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --src) SRC_REPO="$2"; shift 2;;
    --ref) REF="$2"; shift 2;;
    --only) ONLY="$2"; shift 2;;
    --keep) KEEP=1; shift;;
    *) echo "unknown option $1"; exit 2;;
  esac
done

WORK="${MAKTABI_SHOTS_WORK:-/tmp/maktabi-site-shots}"
CACHE="${MAKTABI_SHOTS_CACHE:-/tmp/maktabi-site-shots-cache}"
rm -rf "$WORK"; mkdir -p "$WORK/src" "$CACHE"
echo "== source: $SRC_REPO @ $REF"
git -C "$SRC_REPO" archive "$REF" | tar -x -C "$WORK/src"

PYV="$(grep -m1 -o 'python *3\.[0-9]*' "$WORK/src/README.md" 2>/dev/null | grep -o '3\.[0-9]*' || true)"
SERVER_VENV="$CACHE/server-venv"
if [ ! -x "$SERVER_VENV/bin/python" ] || ! cmp -s "$WORK/src/requirements.txt" "$CACHE/requirements.txt"; then
  echo "== server venv"
  rm -rf "$SERVER_VENV"
  uv venv -q --python "${PYV:-3.13}" "$SERVER_VENV"
  uv pip install -q -p "$SERVER_VENV/bin/python" -r "$WORK/src/requirements.txt"
  cp "$WORK/src/requirements.txt" "$CACHE/requirements.txt"
fi
PW_VENV="$CACHE/playwright-venv"
if [ ! -x "$PW_VENV/bin/python" ]; then
  echo "== playwright venv"
  uv venv -q "$PW_VENV"
  uv pip install -q -p "$PW_VENV/bin/python" playwright pillow
  [ -x /usr/bin/google-chrome ] || "$PW_VENV/bin/python" -m playwright install chromium
fi

export MAKTABI_DATA="$WORK/data" MAKTABI_HOME_OVERRIDE="$WORK" PYTHONUNBUFFERED=1
echo "== demo data (invented)"
"$SERVER_VENV/bin/python" "$HERE/law_prepare.py" --src "$WORK/src" > "$WORK/prepare.log" 2>&1 \
  || { tail -40 "$WORK/prepare.log"; exit 1; }

PORT="$("$SERVER_VENV/bin/python" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
echo "== server on 127.0.0.1:$PORT"
"$SERVER_VENV/bin/python" "$WORK/src/maktabi.py" run --host 127.0.0.1 --port "$PORT" > "$WORK/server.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true; wait $SERVER 2>/dev/null || true; [ $KEEP = 1 ] || rm -rf "$WORK"' EXIT
for _ in $(seq 1 120); do
  curl -sf "http://127.0.0.1:$PORT/health" > /dev/null && break
  sleep 1
done

echo "== capture"
"$PW_VENV/bin/python" "$HERE/capture.py" --law "http://127.0.0.1:$PORT" --law-sessions "$WORK/data/screens-sessions.json" \
  --out "$SITE/assets/screens" ${ONLY:+--only "$ONLY"}
echo "== done: $SITE/assets/screens"
