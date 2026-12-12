"""Tests for Winter Cheer Buddy (stdlib unittest, no robot needed).

Run from the app folder:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import random
import threading
import time
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from winter_cheer_buddy import main as app_main
from winter_cheer_buddy.moves import (
    ALL_MOVES,
    MOVES,
    SURPRISE_IDS,
    SurpriseBag,
    check_keyframe,
)


class MoveSafetyTests(unittest.TestCase):
    def test_every_keyframe_is_within_safe_limits(self) -> None:
        for move in ALL_MOVES:
            for i, k in enumerate(move.keyframes):
                with self.subTest(move=move.id, keyframe=i):
                    self.assertEqual(check_keyframe(k), [])

    def test_every_move_ends_at_neutral(self) -> None:
        for move in ALL_MOVES:
            last = move.keyframes[-1]
            with self.subTest(move=move.id):
                self.assertEqual(
                    (last.roll, last.pitch, last.yaw, last.z_mm, last.body_yaw,
                     last.antenna_right, last.antenna_left),
                    (0, 0, 0, 0, 0, 0, 0),
                )

    def test_all_motors_are_used(self) -> None:
        turns = [MOVES["turn_left"], MOVES["turn_right"]]
        self.assertTrue(all(k.body_yaw > 0 for k in turns[0].keyframes[:-1]))
        self.assertTrue(all(k.body_yaw < 0 for k in turns[1].keyframes[:-1]))
        self.assertTrue(any(k.pitch for k in MOVES["nod"].keyframes))
        self.assertTrue(any(k.roll for k in MOVES["tilt"].keyframes))
        self.assertTrue(any(k.antenna_left and k.antenna_right for k in MOVES["wiggle"].keyframes))
        dance = MOVES["dance"].keyframes
        for attr in ("body_yaw", "yaw", "pitch", "roll", "antenna_left", "antenna_right"):
            with self.subTest(attr=attr):
                self.assertTrue(any(getattr(k, attr) for k in dance))

    def test_buttons_match_page(self) -> None:
        on_buttons = {m.id for m in ALL_MOVES if m.on_button}
        self.assertEqual(on_buttons, {"wiggle", "nod", "tilt", "turn_left", "turn_right", "dance"})


class SurpriseBagTests(unittest.TestCase):
    def test_no_back_to_back_repeats_and_full_rounds(self) -> None:
        for seed in range(200):
            bag = SurpriseBag(SURPRISE_IDS, random.Random(seed))
            picks = [bag.draw() for _ in range(len(SURPRISE_IDS) * 5)]
            for a, b in zip(picks, picks[1:]):
                self.assertNotEqual(a, b, f"seed {seed}: repeat {a}")
            n = len(SURPRISE_IDS)
            for r in range(5):
                self.assertEqual(sorted(picks[r * n:(r + 1) * n]), sorted(SURPRISE_IDS))

    def test_no_repeat_after_regular_button(self) -> None:
        for seed in range(200):
            rng = random.Random(seed)
            bag = SurpriseBag(SURPRISE_IDS, rng)
            for _ in range(30):
                pressed = rng.choice(SURPRISE_IDS)
                bag.note_played(pressed)
                self.assertNotEqual(bag.draw(), pressed)

    def test_needs_two_moves(self) -> None:
        with self.assertRaises(ValueError):
            SurpriseBag(["only"])


class FakeReachy:
    """Records goto_target calls instead of moving a robot."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def goto_target(self, **kw) -> None:  # noqa: ANN003
        self.calls.append(kw)
        time.sleep(0.001)


class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        with mock.patch.object(app_main.WinterCheerBuddy, "_check_daemon_on_localhost", return_value=True):
            self.app = app_main.WinterCheerBuddy()
        # The app's security middleware only trusts local hostnames.
        self.client = TestClient(self.app.settings_app, base_url="http://localhost")
        self.robot = FakeReachy()
        self.thread = threading.Thread(
            target=self.app.run, args=(self.robot, self.app.stop_event), daemon=True
        )
        self.thread.start()
        self.addCleanup(self._stop)
        self._wait_for("ready")

    def _stop(self) -> None:
        self.app.stop_event.set()
        self.thread.join(timeout=5)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(self.app.status()["state"], "resting")

    def _wait_for(self, state: str, timeout: float = 5.0) -> dict:
        end = time.time() + timeout
        while time.time() < end:
            resp = self.client.get("/api/status")
            self.assertEqual(resp.status_code, 200, resp.text)
            s = resp.json()
            if s["state"] == state:
                return s
            time.sleep(0.01)
        self.fail(f"never reached state {state}")

    def test_page_and_moves(self) -> None:
        self.assertIn("Winter Cheer Buddy", self.client.get("/").text)
        ids = {m["id"] for m in self.client.get("/api/moves").json()}
        self.assertEqual(ids, set(MOVES))

    def test_button_plays_move_and_status_follows(self) -> None:
        before = len(self.robot.calls)
        r = self.client.post("/api/move/nod").json()
        self.assertTrue(r["accepted"])
        self.assertEqual(r["status"]["state"], "moving")
        self.assertEqual(r["status"]["move"], "nod")
        s = self._wait_for("ready")
        self.assertEqual(s["moves_done"], 1)
        self.assertEqual(s["last_move"], "nod")
        self.assertEqual(len(self.robot.calls) - before, len(MOVES["nod"].keyframes))

    def test_double_tap_is_refused(self) -> None:
        with mock.patch.object(FakeReachy, "goto_target", lambda self, **kw: time.sleep(0.05)):
            self.assertEqual(self.client.post("/api/move/dance").status_code, 200)
            second = self.client.post("/api/move/nod")
            self.assertEqual(second.status_code, 409)
            self.assertEqual(second.json()["status"]["move"], "dance")
        self._wait_for("ready", timeout=10)

    def test_unknown_or_surprise_only_move_rejected(self) -> None:
        self.assertEqual(self.client.post("/api/move/nope").status_code, 404)
        self.assertEqual(self.client.post("/api/move/shiver").status_code, 404)

    def test_surprise_never_repeats(self) -> None:
        played = []
        for _ in range(len(SURPRISE_IDS) + 3):
            r = self.client.post("/api/surprise").json()
            self.assertTrue(r["status"]["surprise"])
            played.append(r["move"])
            self._wait_for("ready")
        for a, b in zip(played, played[1:]):
            self.assertNotEqual(a, b)
        self.assertEqual(set(played[: len(SURPRISE_IDS)]), set(SURPRISE_IDS))

    def test_robot_error_recovers(self) -> None:
        def boom(self, **kw):  # noqa: ANN001, ANN003
            raise RuntimeError("motor hiccup")

        with mock.patch.object(FakeReachy, "goto_target", boom), self.assertLogs("winter_cheer_buddy", "ERROR"):
            self.client.post("/api/move/wiggle")
            s = self._wait_for("ready")
        self.assertIn("Oops", s["message"])


if __name__ == "__main__":
    unittest.main()
