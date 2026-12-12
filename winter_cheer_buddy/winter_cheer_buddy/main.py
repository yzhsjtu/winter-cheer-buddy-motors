"""Winter Cheer Buddy — a friendly winter helper for Reachy Mini.

How it fits together:
- The web page (static/) has big buttons. Each button POSTs to this app's
  small web API (served by the ReachyMiniApp settings server on port 8042).
- The API never moves the robot itself. It puts the request in a one-slot
  queue. The app's ``run()`` loop is the only code that talks to the robot,
  so moves can never overlap or fight each other.
- A shared ``status`` dict says what Reachy Mini is doing right now; the page
  polls ``GET /api/status`` to show the Live Status badge.

Run it against the simulator (daemon on localhost:8000):
    python -m winter_cheer_buddy.main
then open http://localhost:8042
"""

from __future__ import annotations

import logging
import os
import queue
import threading
import time
from typing import Any

import numpy as np
from fastapi import HTTPException
from fastapi.responses import JSONResponse

from reachy_mini import MoveBusyError, ReachyMini, ReachyMiniApp
from reachy_mini.utils import create_head_pose

from winter_cheer_buddy.moves import (
    ALL_MOVES,
    MOVES,
    SURPRISE_IDS,
    Keyframe,
    Move,
    SurpriseBag,
)

logger = logging.getLogger("winter_cheer_buddy")

# "no_media" keeps the app clean in simulation (no camera / audio needed).
# Set WINTER_CHEER_MEDIA_BACKEND=local (or default) to use the robot's media.
MEDIA_BACKEND = os.environ.get("WINTER_CHEER_MEDIA_BACKEND", "no_media")


def _send_keyframe(reachy_mini: ReachyMini, k: Keyframe) -> None:
    """Move every motor to one keyframe (blocks until the move is done)."""
    head = create_head_pose(
        z=k.z_mm, roll=k.roll, pitch=k.pitch, yaw=k.yaw, mm=True, degrees=True
    )
    reachy_mini.goto_target(
        head=head,
        antennas=np.deg2rad([k.antenna_right, k.antenna_left]),
        body_yaw=float(np.deg2rad(k.body_yaw)),
        duration=k.duration,
        method=k.method,  # type: ignore[arg-type]
    )


class WinterCheerBuddy(ReachyMiniApp):
    """Kid-friendly winter controller that uses every Reachy Mini motor."""

    custom_app_url: str | None = "http://0.0.0.0:8042"
    request_media_backend: str | None = MEDIA_BACKEND

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._lock = threading.Lock()
        self._requests: queue.Queue[tuple[Move, bool]] = queue.Queue(maxsize=1)
        self._bag = SurpriseBag(SURPRISE_IDS)
        self._status: dict[str, Any] = {
            "state": "starting",  # starting | ready | moving | resting | error
            "emoji": "⏳",
            "message": "Reachy Mini is waking up…",
            "move": None,
            "label": None,
            "surprise": False,
            "step": 0,
            "steps": 0,
            "moves_done": 0,
            "surprise_left": len(SURPRISE_IDS),
            "media_backend": self.media_backend,
            "updated": time.time(),
        }
        # Routes are registered here (not in run()) so the page never sees a 404
        # while the robot connection is still being set up.
        if self.settings_app is not None:
            self._register_routes()

    # --- Shared status --------------------------------------------------------

    def _set_status(self, **changes: Any) -> None:
        with self._lock:
            self._status.update(changes, updated=time.time())

    def status(self) -> dict[str, Any]:
        """Snapshot of what Reachy Mini is doing right now."""
        with self._lock:
            return dict(self._status)

    # --- Web API --------------------------------------------------------------

    def _register_routes(self) -> None:
        api = self.settings_app
        assert api is not None

        @api.get("/api/status")
        def get_status() -> dict[str, Any]:
            return self.status()

        @api.get("/api/moves")
        def get_moves() -> list[dict[str, Any]]:
            return [
                {
                    "id": m.id,
                    "label": m.label,
                    "emoji": m.emoji,
                    "on_button": m.on_button,
                    "motors": list(m.motors),
                    "duration": round(m.duration, 2),
                }
                for m in ALL_MOVES
            ]

        @api.post("/api/move/{move_id}")
        def play_move(move_id: str) -> JSONResponse:
            move = MOVES.get(move_id)
            if move is None or not move.on_button:
                raise HTTPException(status_code=404, detail="Unknown move")
            return self._enqueue(move, surprise=False)

        @api.post("/api/surprise")
        def surprise() -> JSONResponse:
            return self._enqueue(None, surprise=True)

    def _enqueue(self, move: Move | None, surprise: bool) -> JSONResponse:
        with self._lock:
            state = self._status["state"]
            if state != "ready":
                return JSONResponse(
                    status_code=409,
                    content={"accepted": False, "reason": state, "status": dict(self._status)},
                )
            if surprise:
                move = MOVES[self._bag.draw()]
            else:
                assert move is not None
                self._bag.note_played(move.id)
            # Flip to "moving" right away so a double-tap is refused.
            self._status.update(
                state="moving",
                emoji=move.emoji,
                message=f"Reachy Mini is {move.doing}!",
                move=move.id,
                label=move.label,
                surprise=surprise,
                step=0,
                steps=len(move.keyframes),
                surprise_left=self._bag.remaining,
                updated=time.time(),
            )
            self._requests.put_nowait((move, surprise))
            return JSONResponse({"accepted": True, "move": move.id, "status": dict(self._status)})

    # --- Robot loop -----------------------------------------------------------

    def _go_neutral(self, reachy_mini: ReachyMini, duration: float = 1.0) -> None:
        _send_keyframe(reachy_mini, Keyframe(duration=duration))

    def _play(self, reachy_mini: ReachyMini, move: Move, stop_event: threading.Event) -> None:
        for i, k in enumerate(move.keyframes, start=1):
            if stop_event.is_set():
                return
            self._set_status(step=i)
            _send_keyframe(reachy_mini, k)

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        """Wake up, then play moves from the queue until asked to stop."""
        self._go_neutral(reachy_mini, duration=1.5)
        self._set_status(state="ready", emoji="✨", message="Ready to play! Press a button.")
        logger.info("Winter Cheer Buddy ready on %s", self.custom_app_url)

        try:
            while not stop_event.is_set():
                try:
                    move, surprise = self._requests.get(timeout=0.2)
                except queue.Empty:
                    continue
                try:
                    self._play(reachy_mini, move, stop_event)
                    with self._lock:
                        done = self._status["moves_done"] + 1
                    self._set_status(
                        state="ready",
                        emoji="✨",
                        message=(
                            f"Ta-da! That was {move.label}. Press another button!"
                        ),
                        move=None,
                        step=0,
                        steps=0,
                        moves_done=done,
                        last_move=move.id,
                        last_label=move.label,
                        last_surprise=surprise,
                    )
                except MoveBusyError:
                    # Something else (e.g. the dashboard) is moving the robot.
                    self._set_status(
                        state="ready",
                        emoji="⏸️",
                        message="Reachy Mini is busy with something else. Try again soon!",
                        move=None,
                        step=0,
                        steps=0,
                    )
                except Exception:
                    logger.exception("Move %s failed", move.id)
                    self._set_status(
                        state="ready",
                        emoji="🙈",
                        message="Oops! That move got stuck. Let's try another one.",
                        move=None,
                        step=0,
                        steps=0,
                    )
        finally:
            self._set_status(state="resting", emoji="😴", message="Going back to rest…", move=None)
            try:
                self._go_neutral(reachy_mini, duration=1.0)
            except Exception:  # pragma: no cover - best effort on shutdown
                logger.exception("Could not return to neutral pose")
            self._set_status(message="Resting. See you next time! ❄️")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app = WinterCheerBuddy()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
