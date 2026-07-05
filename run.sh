#!/usr/bin/env bash
# WatchMesh Dashboard — macOS / Linux local launcher
set -euo pipefail
cd "$(dirname "$0")"

pick_port() {
  for p in 8080 8090 8081 8091 8000 8001; do
    if ! (echo > /dev/tcp/127.0.0.1/$p) >/dev/null 2>&1; then echo "$p"; return; fi
  done
  echo 8080
}

PORT="$(pick_port)"
URL="http://localhost:${PORT}/"

open_url() {
  if command -v open >/dev/null 2>&1; then open "$URL"
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL"
  fi
}

echo
echo "  WatchMesh Dashboard"
echo "  Serving  $(pwd)/static"
echo "  URL      $URL"
echo "  Press Ctrl+C to stop"
echo

# Prefer python3 (macOS 3.9+, most Linux distros ship it)
if command -v python3 >/dev/null 2>&1; then
  ( sleep 1; open_url ) &
  exec python3 -m http.server "$PORT" --directory static
elif command -v python >/dev/null 2>&1; then
  ( sleep 1; open_url ) &
  exec python -m http.server "$PORT" --directory static
elif command -v npx >/dev/null 2>&1; then
  ( sleep 1; open_url ) &
  exec npx --yes http-server ./static -p "$PORT" -c-1
else
  echo "ERROR: need python3 or npx to serve static files" >&2
  exit 1
fi
