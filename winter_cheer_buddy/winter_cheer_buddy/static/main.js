// Winter Cheer Buddy — page logic.
// Buttons ask the app to play a move; the Live Status badge polls the app
// to show what Reachy Mini is doing right now.

const statusEl = document.getElementById("status");
const statusEmoji = document.getElementById("status-emoji");
const statusText = document.getElementById("status-text");
const progressEl = document.getElementById("progress");
const counterEl = document.getElementById("counter");
const counterNum = document.getElementById("counter-num");
const surpriseHint = document.getElementById("surprise-hint");
const buttons = Array.from(document.querySelectorAll(".move-btn"));

let lastStatus = null;

// ---------- Live status ----------

function render(status) {
    lastStatus = status;
    const state = status.state || "offline";
    statusEl.className = `status status--${state}`;
    statusEmoji.textContent = status.emoji || "❄️";
    let text = status.message || "";
    if (state === "moving" && status.surprise) {
        text = `🎁 Surprise! ${text}`;
    }
    statusText.textContent = text;

    // Progress dots: one per step of the current move.
    const steps = state === "moving" ? status.steps || 0 : 0;
    if (progressEl.childElementCount !== steps) {
        progressEl.replaceChildren(...Array.from({ length: steps }, () => document.createElement("span")));
    }
    Array.from(progressEl.children).forEach((dot, i) => {
        dot.classList.toggle("done", i < (status.step || 0));
    });

    // Only one move at a time: lock every button while one is playing.
    // Reset to Center stays available mid-move (it stops the move), but not
    // while a reset is already running.
    const canPlay = state === "ready";
    const canReset = canPlay || (state === "moving" && status.move !== "reset");
    for (const btn of buttons) {
        btn.disabled = btn.dataset.move === "reset" ? !canReset : !canPlay;
        const isPlaying =
            state === "moving" &&
            (status.surprise ? btn.dataset.move === "surprise" : btn.dataset.move === status.move);
        btn.classList.toggle("playing", isPlaying);
        btn.setAttribute("aria-pressed", String(isPlaying));
    }

    // Move Counter badge: pops when the number goes up.
    const n = status.moves_done || 0;
    const shown = Number(counterNum.textContent) || 0;
    if (n !== shown) {
        counterNum.textContent = String(n);
        counterEl.setAttribute("aria-label", `Reachy Mini has done ${n} ${n === 1 ? "move" : "moves"}`);
        if (n > shown) {
            counterEl.classList.remove("bump");
            void counterEl.offsetWidth; // restart the CSS animation
            counterEl.classList.add("bump");
        }
    }

    if (typeof status.surprise_left === "number") {
        surpriseHint.textContent =
            status.surprise_left > 0
                ? `${status.surprise_left} surprises left before they mix again`
                : "A brand-new mix of surprises is ready!";
    }
}

function renderOffline() {
    render({
        state: "offline",
        emoji: "🔌",
        message: "Can't reach Winter Cheer Buddy. Is the app running?",
        moves_done: lastStatus ? lastStatus.moves_done : 0,
    });
}

async function poll() {
    try {
        const resp = await fetch("/api/status", { cache: "no-store" });
        if (!resp.ok) throw new Error(resp.status);
        render(await resp.json());
    } catch (e) {
        renderOffline();
    } finally {
        setTimeout(poll, document.hidden ? 1500 : 400);
    }
}

// ---------- Buttons ----------

async function requestMove(moveId) {
    const url = moveId === "surprise" ? "/api/surprise" : `/api/move/${moveId}`;
    // Lock buttons right away so a double-tap can't send two moves.
    for (const btn of buttons) btn.disabled = true;
    try {
        const resp = await fetch(url, { method: "POST" });
        const data = await resp.json();
        if (data.status) render(data.status);
    } catch (e) {
        renderOffline();
    }
}

for (const btn of buttons) {
    btn.addEventListener("click", () => requestMove(btn.dataset.move));
}

// ---------- Gentle falling snowflakes (visual only) ----------

function startSnow() {
    const canvas = document.getElementById("snow");
    const ctx = canvas.getContext("2d");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let flakes = [];
    let w = 0;
    let h = 0;

    function resize() {
        const dpr = window.devicePixelRatio || 1;
        w = window.innerWidth;
        h = window.innerHeight;
        canvas.width = w * dpr;
        canvas.height = h * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        const count = Math.round(Math.min(90, (w * h) / 14000));
        flakes = Array.from({ length: count }, () => newFlake(true));
    }

    function newFlake(anywhere) {
        return {
            x: Math.random() * w,
            y: anywhere ? Math.random() * h : -10,
            r: 1.5 + Math.random() * 3.5,
            speed: 12 + Math.random() * 28, // px per second: gentle
            drift: 0.4 + Math.random() * 0.8,
            phase: Math.random() * Math.PI * 2,
            alpha: 0.55 + Math.random() * 0.4,
        };
    }

    function draw() {
        ctx.clearRect(0, 0, w, h);
        for (const f of flakes) {
            ctx.beginPath();
            ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255, 255, 255, ${f.alpha})`;
            ctx.shadowColor = "rgba(120, 170, 230, 0.6)";
            ctx.shadowBlur = 4;
            ctx.fill();
        }
    }

    let last = performance.now();
    function tick(now) {
        // Clamp dt so flakes don't jump after the tab was hidden.
        const dt = Math.min(0.05, (now - last) / 1000);
        last = now;
        for (const f of flakes) {
            f.phase += dt * f.drift;
            f.y += f.speed * dt;
            f.x += Math.sin(f.phase) * 12 * dt;
            if (f.y > h + 10) Object.assign(f, newFlake(false));
            if (f.x > w + 10) f.x = -10;
            if (f.x < -10) f.x = w + 10;
        }
        draw();
        requestAnimationFrame(tick);
    }

    window.addEventListener("resize", resize);
    resize();
    if (reduceMotion) {
        draw(); // still snowy, just not moving
    } else {
        requestAnimationFrame(tick);
    }
}

startSnow();
poll();
