---
title: Winter Cheer Buddy
emoji: ⛄
colorFrom: blue
colorTo: indigo
sdk: static
pinned: false
short_description: Kid-friendly winter buttons that move all of Reachy Mini
tags:
 - reachy_mini
 - reachy_mini_python_app
---

# ⛄ Winter Cheer Buddy

A friendly winter helper for Reachy Mini. Kids press big, colourful buttons on a web page,
and Reachy Mini wiggles, nods, tilts, turns and dances. Every motor gets used: the head,
both antennas and the body rotation.

| Button | What Reachy Mini does |
|---|---|
| 📡 Wiggle Antennas | Both antennas swing back and forth |
| 🙂 Nod Yes | Head nods up and down |
| 🤔 Tilt Head | Curious tilt to one side, then the other |
| ⬅️ Turn Left / ➡️ Turn Right | Body rotates (head follows), then returns to centre |
| 💃 Winter Dance | ~9 s dance mixing body sways, head bobs, tilts and antenna wiggles |
| 🎁 Surprise Me! | A random move, including 4 surprise-only moves (🥶 Shiver, 🔭 Snowflake Peek, 👋 Happy Hello, ⛄ Snowball Bounce) |
| 🎯 Reset to Center | Smoothly glides head, antennas and body back to center (1.4 s). Works any time: pressed mid-move, it stops that move at its next step and then centers. |

**Surprise Me never repeats.** It works like drawing names from a hat. All 10 moves come out
once before the hat is refilled, and it never plays the move that just played, even if that
move came from a regular button.

The page also has gentle falling snowflakes (they stay still if the device asks for reduced
motion). A **Live Status badge** shows what Reachy Mini is doing right now, with a progress dot
for each step of the move. A 🏆 **Move Counter** badge shows how many moves Reachy Mini has
finished. It counts each completed trick, including surprises. Resets and moves stopped by a
reset don't count.

## Run it with the simulator

1. Start **Reachy Mini Control** with the simulator, so the daemon is on `localhost:8000`.
2. From this folder:

   ```bash
   ./run.sh
   # or directly:
   ~/.local/share/reachy-mini-control/.venv/bin/python -m winter_cheer_buddy.main
   ```

3. Open **http://localhost:8042**. Other devices on the same network can use
   `http://<this-computer's-IP>:8042`.
4. Press **Ctrl+C** to stop. The robot returns to its rest pose.

The app uses the `no_media` backend by default, so it needs no camera or audio and runs
cleanly in simulation. To use the robot's media instead, set
`WINTER_CHEER_MEDIA_BACKEND=local` (or `default`).

Use the Python that matches your daemon's version. Reachy Mini Control's own venv
(`~/.local/share/reachy-mini-control/.venv`) always matches. `run.sh` tries it first, and you
can override it with `PYTHON=/path/to/python ./run.sh`.

## How it works

```
browser (static/)  ──POST /api/move/<id>, /api/surprise──▶  FastAPI (port 8042)
        ▲                                                     │ one-slot queue
        └────────── GET /api/status (every 0.4 s) ◀──────────┤
                                                              ▼
                                         run() loop ──goto_target()──▶ daemon :8000
```

- `winter_cheer_buddy/moves.py`: all choreography as plain data (keyframes in degrees),
  safety limits, and the no-repeat `SurpriseBag`. Tweak moves here.
- `winter_cheer_buddy/main.py`: the `ReachyMiniApp`. Only the `run()` loop talks to the robot,
  one move at a time. A second tap while a move plays is refused (HTTP 409), so moves never
  overlap. The only exception is Reset to Center: it sets a flag that stops the playing move at
  its next keyframe (each keyframe is ≤ 1.4 s), and then the reset runs.
- `winter_cheer_buddy/static/`: the kid-friendly page (HTML, CSS, JS, snowflake canvas).

### Safety

Every keyframe is checked against limits that are stricter than the official ones:

- head pitch and roll: ≤ 25° (official limit 40°)
- body: ≤ 45° (official 160°)
- head–body yaw gap: ≤ 30° (official 65°)
- antennas: ≤ 50°
- head lift: ≤ 12 mm

When the body turns, the head turns with it. Every move ends at the neutral pose.

## Tests

```bash
~/.local/share/reachy-mini-control/.venv/bin/python -m unittest discover -s tests -v
```

The tests cover move safety limits, every motor being used, no-repeat surprises, the web API,
double-tap refusal, Reset to Center (when idle and mid-move), the move counter and recovery
from a robot error. They use a fake robot, so no simulator is needed.
