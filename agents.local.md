# agents.local.md — Winter Cheer Buddy

Session notes for AI agents (per reachy_mini AGENTS.md).

- App: Winter Cheer Buddy, in `winter_cheer_buddy/` (Python app, made with reachy-mini-app-assistant)
- Robot: Reachy Mini Control simulator (mockup sim), daemon on localhost:8000, daemon v1.15.1
- Python: ~/.local/share/reachy-mini-control/.venv/bin/python (reachy_mini 1.15.1, matches daemon);
  alt /workspace/reachy-winter-preview/.venv/bin/python (1.16.0)
- Media backend: no_media (env WINTER_CHEER_MEDIA_BACKEND to override)
- Run: `winter_cheer_buddy/run.sh` → http://localhost:8042 ; stop with Ctrl+C / SIGINT
  (SIGTERM skips the cleanup that returns to neutral and re-acquires media)
- Tests: `python -m unittest discover -s tests` (no pytest in the venvs)
- Gotcha: the settings server's LocalNetworkGuardMiddleware rejects Host "testserver";
  TestClient needs base_url="http://localhost"
- Defaults chosen: no sound, ages 5–8, medium energy, fixed snowy theme, not published
