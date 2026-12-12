"""Winter Cheer Buddy choreography.

Every move is a list of keyframes. A keyframe is one smooth ``goto_target``
call: where the head, antennas and body should be, and how long to take
getting there. Keeping moves as plain data (no robot code here) means they
can be checked for safety in tests without a robot or simulator.

Angles are in degrees here (easy to read and tweak) and converted to radians
only at the moment they are sent to the robot.

Sign conventions (Reachy Mini):
- head pitch > 0 looks down, < 0 looks up
- head roll  > 0 / < 0 tilts toward one shoulder or the other
- yaw / body_yaw > 0 turns left (seen from behind the robot)
- antennas are sent as [right, left]
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

# --- Safety limits -----------------------------------------------------------
# Official limits (AGENTS.md): head pitch/roll ±40°, body yaw ±160°,
# |head yaw - body yaw| <= 65°. We stay well inside them for a kid-facing app.
MAX_HEAD_PITCH_ROLL_DEG = 25.0
MAX_HEAD_YAW_DEG = 60.0
MAX_BODY_YAW_DEG = 45.0
MAX_HEAD_BODY_YAW_DELTA_DEG = 30.0
MAX_ANTENNA_DEG = 50.0
MAX_HEAD_Z_MM = 12.0
MIN_KEYFRAME_S = 0.1


@dataclass(frozen=True)
class Keyframe:
    """One smooth motion step for every motor."""

    duration: float
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0
    z_mm: float = 0.0
    antenna_right: float = 0.0
    antenna_left: float = 0.0
    body_yaw: float = 0.0
    method: str = "minjerk"  # linear | minjerk | ease_in_out | cartoon


@dataclass(frozen=True)
class Move:
    """A named, kid-friendly gesture."""

    id: str
    label: str
    emoji: str
    doing: str  # Status text while it plays: "Reachy is ..."
    keyframes: tuple[Keyframe, ...]
    in_surprise_bag: bool = True
    on_button: bool = True
    motors: tuple[str, ...] = field(default=())

    @property
    def duration(self) -> float:
        """Total play time in seconds."""
        return sum(k.duration for k in self.keyframes)


NEUTRAL = Keyframe(duration=1.0)


def _kf(duration: float, **kw: float | str) -> Keyframe:
    return Keyframe(duration=duration, **kw)  # type: ignore[arg-type]


# --- Button moves -------------------------------------------------------------

WIGGLE = Move(
    id="wiggle",
    label="Wiggle Antennas",
    emoji="📡",
    doing="wiggling both antennas",
    motors=("antennas",),
    keyframes=(
        _kf(0.35, antenna_right=35, antenna_left=-35),
        _kf(0.3, antenna_right=-35, antenna_left=35),
        _kf(0.3, antenna_right=35, antenna_left=-35),
        _kf(0.3, antenna_right=-35, antenna_left=35),
        _kf(0.3, antenna_right=35, antenna_left=-35),
        _kf(0.4),
    ),
)

NOD = Move(
    id="nod",
    label="Nod Yes",
    emoji="🙂",
    doing="nodding yes",
    motors=("head",),
    keyframes=(
        _kf(0.4, pitch=16),
        _kf(0.35, pitch=-8),
        _kf(0.35, pitch=16),
        _kf(0.35, pitch=-8),
        _kf(0.4),
    ),
)

TILT = Move(
    id="tilt",
    label="Tilt Head",
    emoji="🤔",
    doing="tilting its head, curious",
    motors=("head",),
    keyframes=(
        _kf(0.6, roll=20, antenna_right=15, antenna_left=-15),
        _kf(0.5, roll=20, antenna_right=15, antenna_left=-15),  # hold: "hmm?"
        _kf(0.8, roll=-20, antenna_right=-15, antenna_left=15),
        _kf(0.5, roll=-20, antenna_right=-15, antenna_left=15),
        _kf(0.6),
    ),
)

TURN_LEFT = Move(
    id="turn_left",
    label="Turn Left",
    emoji="⬅️",
    doing="turning its body to the left",
    motors=("body", "head"),
    keyframes=(
        # Head yaw follows the body, so the whole robot turns together.
        _kf(1.0, body_yaw=40, yaw=40, method="ease_in_out"),
        _kf(0.6, body_yaw=40, yaw=40, roll=8, antenna_right=20, antenna_left=-20),
        _kf(1.0, method="ease_in_out"),
    ),
)

TURN_RIGHT = Move(
    id="turn_right",
    label="Turn Right",
    emoji="➡️",
    doing="turning its body to the right",
    motors=("body", "head"),
    keyframes=(
        _kf(1.0, body_yaw=-40, yaw=-40, method="ease_in_out"),
        _kf(0.6, body_yaw=-40, yaw=-40, roll=-8, antenna_right=20, antenna_left=-20),
        _kf(1.0, method="ease_in_out"),
    ),
)

DANCE = Move(
    id="dance",
    label="Winter Dance",
    emoji="💃",
    doing="doing the Winter Dance",
    motors=("head", "antennas", "body"),
    keyframes=(
        # Intro: antennas up, little bob.
        _kf(0.5, pitch=-6, antenna_right=-30, antenna_left=30),
        _kf(0.4, pitch=8, antenna_right=30, antenna_left=-30),
        # Sway left / right with the body, head tilting into the sway.
        _kf(0.7, body_yaw=25, yaw=25, roll=12, antenna_right=35, antenna_left=35),
        _kf(0.7, body_yaw=-25, yaw=-25, roll=-12, antenna_right=-35, antenna_left=-35),
        _kf(0.7, body_yaw=25, yaw=25, roll=12, antenna_right=35, antenna_left=35),
        _kf(0.7, body_yaw=-25, yaw=-25, roll=-12, antenna_right=-35, antenna_left=-35),
        # Bouncy nods facing forward.
        _kf(0.5, pitch=12, z_mm=-5, antenna_right=25, antenna_left=-25),
        _kf(0.35, pitch=-6, z_mm=8, antenna_right=-25, antenna_left=25, method="cartoon"),
        _kf(0.35, pitch=12, z_mm=-5, antenna_right=25, antenna_left=-25),
        _kf(0.35, pitch=-6, z_mm=8, antenna_right=-25, antenna_left=25, method="cartoon"),
        # Big look-around twirl.
        _kf(0.8, body_yaw=40, yaw=55, pitch=-8, antenna_right=40, antenna_left=-40),
        _kf(1.1, body_yaw=-40, yaw=-55, pitch=-8, antenna_right=-40, antenna_left=40),
        # Ta-da!
        _kf(0.7, pitch=-10, z_mm=10, antenna_right=-45, antenna_left=45, method="cartoon"),
        _kf(0.5, pitch=-10, z_mm=10, antenna_right=-45, antenna_left=45),
        _kf(0.8),
    ),
)

# --- Surprise-only moves (not on their own button) ---------------------------

SHIVER = Move(
    id="shiver",
    label="Brrr! Chilly Shiver",
    emoji="🥶",
    doing="shivering — brrr, it's chilly",
    on_button=False,
    motors=("head", "antennas"),
    keyframes=(
        _kf(0.3, pitch=6, z_mm=-6),  # hunch up
        *(
            _kf(0.12, roll=r, pitch=6, z_mm=-6, antenna_right=a, antenna_left=a, method="linear")
            for r, a in [(6, 15), (-6, -15)] * 5
        ),
        _kf(0.5),
    ),
)

PEEK = Move(
    id="peek",
    label="Snowflake Peek",
    emoji="🔭",
    doing="looking up at the snowflakes",
    on_button=False,
    motors=("head", "antennas", "body"),
    keyframes=(
        _kf(0.8, pitch=-18, yaw=20, body_yaw=10, antenna_right=-25, antenna_left=25),
        _kf(0.5, pitch=-18, yaw=20, body_yaw=10, roll=10, antenna_right=-25, antenna_left=25),
        _kf(1.0, pitch=-18, yaw=-20, body_yaw=-10, roll=-10, antenna_right=-25, antenna_left=25),
        _kf(0.5, pitch=-18, yaw=-20, body_yaw=-10, antenna_right=-25, antenna_left=25),
        _kf(0.9),
    ),
)

HELLO = Move(
    id="hello",
    label="Happy Hello",
    emoji="👋",
    doing="waving hello",
    on_button=False,
    motors=("head", "antennas", "body"),
    keyframes=(
        _kf(0.7, body_yaw=15, yaw=15, roll=10),
        _kf(0.3, body_yaw=15, yaw=15, roll=10, antenna_right=-40),
        _kf(0.3, body_yaw=15, yaw=15, roll=10, antenna_right=10),
        _kf(0.3, body_yaw=15, yaw=15, roll=10, antenna_right=-40),
        _kf(0.6, body_yaw=-15, yaw=-15, roll=-10),
        _kf(0.3, body_yaw=-15, yaw=-15, roll=-10, antenna_left=40),
        _kf(0.3, body_yaw=-15, yaw=-15, roll=-10, antenna_left=-10),
        _kf(0.3, body_yaw=-15, yaw=-15, roll=-10, antenna_left=40),
        _kf(0.7),
    ),
)

BOUNCE = Move(
    id="bounce",
    label="Snowball Bounce",
    emoji="⛄",
    doing="bouncing like a snowball",
    on_button=False,
    motors=("head", "antennas"),
    keyframes=(
        _kf(0.4, z_mm=-6, pitch=6),
        _kf(0.3, z_mm=10, pitch=-6, antenna_right=-30, antenna_left=30, method="cartoon"),
        _kf(0.3, z_mm=-6, pitch=6),
        _kf(0.3, z_mm=10, pitch=-6, antenna_right=-30, antenna_left=30, method="cartoon"),
        _kf(0.3, z_mm=-6, pitch=6),
        _kf(0.3, z_mm=10, pitch=-6, antenna_right=-30, antenna_left=30, method="cartoon"),
        _kf(0.6),
    ),
)

# --- Reset to Center -------------------------------------------------------------

RESET_ID = "reset"
RESET = Move(
    id=RESET_ID,
    label="Reset to Center",
    emoji="🎯",
    doing="gliding back to center",
    in_surprise_bag=False,  # a helper button, not a trick
    motors=("head", "antennas", "body"),
    # One slow, smooth step from wherever the robot is to neutral, so even a
    # move interrupted halfway (body turned, head tilted) comes home gently.
    keyframes=(_kf(1.4, method="minjerk"),),
)

ALL_MOVES: tuple[Move, ...] = (
    WIGGLE, NOD, TILT, TURN_LEFT, TURN_RIGHT, DANCE, SHIVER, PEEK, HELLO, BOUNCE, RESET,
)
MOVES: dict[str, Move] = {m.id: m for m in ALL_MOVES}


# --- Safety check -------------------------------------------------------------

def check_keyframe(k: Keyframe) -> list[str]:
    """Return a list of problems with a keyframe (empty list means safe)."""
    problems = []
    if k.duration < MIN_KEYFRAME_S:
        problems.append(f"duration {k.duration}s < {MIN_KEYFRAME_S}s")
    for name in ("roll", "pitch"):
        if abs(getattr(k, name)) > MAX_HEAD_PITCH_ROLL_DEG:
            problems.append(f"head {name} {getattr(k, name)}° too large")
    if abs(k.yaw) > MAX_HEAD_YAW_DEG:
        problems.append(f"head yaw {k.yaw}° too large")
    if abs(k.body_yaw) > MAX_BODY_YAW_DEG:
        problems.append(f"body yaw {k.body_yaw}° too large")
    if abs(k.yaw - k.body_yaw) > MAX_HEAD_BODY_YAW_DELTA_DEG:
        problems.append(f"head/body yaw gap {abs(k.yaw - k.body_yaw)}° too large")
    for name in ("antenna_right", "antenna_left"):
        if abs(getattr(k, name)) > MAX_ANTENNA_DEG:
            problems.append(f"{name} {getattr(k, name)}° too large")
    if abs(k.z_mm) > MAX_HEAD_Z_MM:
        problems.append(f"head z {k.z_mm}mm too large")
    if k.method not in {"linear", "minjerk", "ease_in_out", "cartoon"}:
        problems.append(f"unknown method {k.method!r}")
    return problems


# --- Surprise Me: no repeats ---------------------------------------------------

class SurpriseBag:
    """Hand out moves at random without repeats.

    Like drawing names from a hat: every move comes out once before the hat is
    refilled. When it is refilled, the move that just played is never drawn
    first, so the same move never plays twice in a row.
    """

    def __init__(self, move_ids: list[str], rng: random.Random | None = None) -> None:
        if len(move_ids) < 2:
            raise ValueError("Need at least two moves to avoid repeats")
        self._all = list(move_ids)
        self._rng = rng or random.Random()
        self._bag: list[str] = []
        self.last: str | None = None

    def _avoid_last_on_top(self) -> None:
        # The bag is popped from the end: make sure that isn't the last move.
        if self._bag and self._bag[-1] == self.last:
            swap = self._rng.randrange(len(self._bag) - 1)
            self._bag[-1], self._bag[swap] = self._bag[swap], self._bag[-1]

    def draw(self) -> str:
        """Return the next surprise move id (never the same as the last move)."""
        if self._bag == [self.last]:
            # Only the move that just played is left: skip it, start a new round.
            self._bag = []
        if not self._bag:
            self._bag = self._all.copy()
            self._rng.shuffle(self._bag)
        self._avoid_last_on_top()
        self.last = self._bag.pop()
        return self.last

    def note_played(self, move_id: str) -> None:
        """Remember a move played from a regular button, so Surprise won't repeat it next."""
        self.last = move_id

    @property
    def remaining(self) -> int:
        """How many surprises are left before the hat is refilled."""
        return len(self._bag)


SURPRISE_IDS: list[str] = [m.id for m in ALL_MOVES if m.in_surprise_bag]
