# Winter Cheer Buddy — Plan

## What you want (my understanding)

A friendly winter helper app for Reachy Mini, built for kids. It's a web page with
big, colourful buttons that move **every** motor on the robot:

| Button | What Reachy Mini does | Motors used |
|---|---|---|
| ❄️ Wiggle Antennas | Both antennas swing back and forth a few times | left + right antenna |
| 🙂 Nod Yes | Head nods up and down | head (pitch) |
| 🤔 Tilt Head | Head tilts side to side, curious-puppy style | head (roll) |
| ⬅️ Turn Left / ➡️ Turn Right | Body rotates left or right, then returns to centre | body rotation |
| 💃 Winter Dance | A ~6–8 s dance mixing head bobs, antenna wiggles and body sways | all motors |
| 🎁 Surprise Me! | Plays a random move, never the same one twice in a row, and works through every move before any repeats | depends on pick |

Plus:
- **Gentle falling snowflakes** in the page background (visual only, soft and slow).
- A **Live Status badge** ("Reachy is nodding…", "Reachy is dancing! 💃", "Ready to play ✨")
  that always shows what the robot is doing right now.

## Decisions (answered 2026-12-12)

- **App type:** on-robot style **Python app** (not JS), scaffolded with the official
  `reachy-mini-app-assistant`, running locally against the Reachy Mini Control simulator on
  `localhost:8000`. Python: `~/.local/share/reachy-mini-control/.venv` (matches daemon 1.15.1),
  or `/workspace/reachy-winter-preview/.venv` (1.16.0).
- **Media:** `no_media` by default, so it runs cleanly in simulation. Override with
  `WINTER_CHEER_MEDIA_BACKEND=local`.
- **Other questions (defaults chosen):** no sounds; ages ~5–8 (emoji + short label); medium
  energy; fixed snowy light-blue theme; local build only, not published.
- **Extras:** Surprise Me also has 4 surprise-only moves (Shiver, Snowflake Peek, Happy Hello,
  Snowball Bounce).

## Status: built ✅ — see `winter_cheer_buddy/README.md`

## Original JS-based proposal (superseded by the decisions above)

## Technical approach

Following the reachy_mini `AGENTS.md` and `skills/create-js-app.md`:

1. **JS (Live/Web) app**, deployed as a Hugging Face Space. Kids or parents open a link on a
   phone or tablet and play. There's nothing to install on the robot.
2. **TypeScript + Vite** golden-path scaffold, using the host shell (`mountHost` / `connectToHost`),
   so sign-in, robot picker and the top bar come built in.
3. SDK pinned to `@pollen-robotics/reachy-mini-sdk@1.16.0` (the latest today).
4. **Motion**: each gesture is a short keyframed tween sent with `setHeadRpyDeg`,
   `setAntennasDeg` and `setBodyYawDeg`. When the body turns, the head yaw follows it, so the
   body never twists more than the 65° the head allows. All angles stay well inside safe limits
   (head ±20°, body ±45°).
5. **One move at a time**: buttons are disabled while a move plays, so double taps can't make
   the robot jerky. The status badge is driven by the same "current move" state.
6. **Surprise Me without repeats**: a shuffled "bag" of all moves. Pick from the bag until it's
   empty, then reshuffle, and never start a new bag with the move that just played.
7. **Snowflakes**: a CSS/canvas animation (visual only, not robot-clocked), which respects
   `prefers-reduced-motion`.
8. **Safety**: `onLeave(() => safelyReturnToPose(reachy))` sends the robot back to rest when
   someone leaves.
9. **Mobile-first**: big touch targets (≥ 72px), rounded friendly font, high contrast, works
   in portrait.

Files: `package.json`, `README.md` (Space frontmatter), `index.html`, `vite.config.ts`,
`tsconfig.json`, `.gitignore`, `src/dispatch.ts`, `src/embed.ts`, `src/moves.ts`,
`src/style.css`, `public/icon.svg`.

## Questions (please fill in the answers)

**Q1. App type:** Are you OK with a JS/web app on a Hugging Face Space (recommended), or do
you need an on-robot Python app (e.g. for use without internet)?
> Answer:

**Q2. Robot:** Do you have a Reachy Mini **Lite** (USB) or **Wireless**? Or are you testing
in simulation for now?
> Answer:

**Q3. Sounds:** Should the robot (or the page) play little sounds, like a jingle during the dance
or a "boop" on each button? Default: no sound.
> Answer:

**Q4. Age / reading level:** Roughly how old are the kids? This decides whether buttons are
mostly emoji + one word (ages 3–6) or short phrases (7+).
> Answer:

**Q5. Energy level:** Should moves be gentle and calm, or bouncy and energetic?
Default: medium, playful but not fast.
> Answer:

**Q6. Deploy:** Should I also create and push the Hugging Face Space (needs your HF username
and `hf` CLI login), or just build it locally for you to push?
> Answer:

**Q7. Theme:** Follow the host's light/dark theme (standard), or always use a fixed snowy
light-blue look?
> Answer:
