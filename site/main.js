import { DeskmateSim } from "./simulator/deskmate-sim.js";

const $ = (s) => document.querySelector(s);
const log = $("#log");
const addLog = (dir, line) => {
  if (dir === "in" && (line === "HB" || line.startsWith("PS:seen"))) return;
  const li = document.createElement("li");
  li.className = dir;
  li.textContent = (dir === "in" ? "laptop → " : "robot  → ") + line;
  log.appendChild(li);
  while (log.children.length > 200) log.firstChild.remove();
  log.scrollTop = log.scrollHeight;
};

const camText = (s) => {
  $("#slouch").disabled = $("#situp").disabled = !s.camOn;
  $("#camstate").innerHTML = s.camOn
    ? "Camera: <b>on</b> (simulated). Calibrates in ~10 s; press Slouch and the robot hears about it after 45 s (like the real engine)."
    : "Camera: off. Open Work mode and tap <i>Enable camera</i>.";
};

let sim;
try {
  sim = await DeskmateSim.create({ canvas: $("#screen"), wasmUrl: "simulator/deskmate.wasm", onLine: addLog, onState: camText });
} catch (e) {
  $("#simulator .sim").innerHTML = `<p class="muted">The simulator couldn't start (${e.message}). Open the site over http(s), not from a file.</p>`;
  throw e;
}

// start only when visible: saves battery on phones
const io = new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? sim.start() : sim.stop())), { threshold: 0.05 });
io.observe($("#screen"));

const press = (group, btn) => group.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
const [wxSeg, speedSeg] = document.querySelectorAll(".seg");
const temps = { 0: [16, 19, 9], 2: [13, 15, 8], 45: [8, 10, 5], 61: [9, 11, 6], 71: [-1, 1, -4] };
wxSeg.addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  press(wxSeg, b);
  const code = +b.dataset.code, [t, hi, lo] = temps[code];
  sim.setWeather({ code, temp: t, hi, lo });
});
$("#night").addEventListener("change", (e) => sim.setWeather({ day: e.target.checked ? 0 : 1 }));
speedSeg.addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  press(speedSeg, b); sim.speed = +b.dataset.speed;
});
$("#skip1").addEventListener("click", () => sim.skip(60_000));
$("#skip3").addEventListener("click", () => sim.skip(180_000));
$("#linked").addEventListener("change", (e) => sim.setLinked(e.target.checked));
$("#voice").addEventListener("change", (e) => { sim.voice = e.target.checked; if (!sim.voice) speechSynthesis?.cancel(); });
$("#slouch").addEventListener("click", () => sim.setPosture(false));
$("#situp").addEventListener("click", () => sim.setPosture(true));

// start on cloudy weather, matching the default
press(wxSeg, wxSeg.querySelector('[data-code="2"]'));
sim.setWeather({ code: 2, temp: 13, hi: 15, lo: 8 });
