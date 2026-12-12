#!/usr/bin/env bash
# Start Winter Cheer Buddy against a local daemon / simulator on localhost:8000.
# Then open http://localhost:8042 in a browser. Press Ctrl+C to stop
# (the robot goes back to its rest pose).
set -euo pipefail
cd "$(dirname "$0")"

if [[ -z "${PYTHON:-}" ]]; then
  for candidate in \
      "$HOME/.local/share/reachy-mini-control/.venv/bin/python" \
      "/workspace/reachy-winter-preview/.venv/bin/python"; do
    if [[ -x "$candidate" ]]; then PYTHON="$candidate"; break; fi
  done
fi
: "${PYTHON:?Set PYTHON to a Python that has reachy-mini installed}"

if ! curl -s -m 2 http://localhost:8000/api/daemon/status >/dev/null; then
  echo "No Reachy Mini daemon on localhost:8000 — start Reachy Mini Control (simulator) first." >&2
  exit 1
fi

export WINTER_CHEER_MEDIA_BACKEND="${WINTER_CHEER_MEDIA_BACKEND:-no_media}"
echo "Using $PYTHON (media backend: $WINTER_CHEER_MEDIA_BACKEND)"
echo "Open http://localhost:8042"
exec "$PYTHON" -m winter_cheer_buddy.main
