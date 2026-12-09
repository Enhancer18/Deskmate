// DESKMATE browser simulator
// Runs the real firmware (compiled to WebAssembly from firmware/DESKMATE/DESKMATE.ino) and plays the
// part of the laptop companion app: it answers the robot's serial messages with time, weather, music
// and (simulated) posture events, and speaks reminders with the browser's own voice.
//
//   const sim = await DeskmateSim.create({ canvas, wasmUrl: "deskmate.wasm", onLine });
//
export class DeskmateSim {
  static async create(opts) {
    const s = new DeskmateSim(opts);
    await s.load(opts.wasmUrl || "deskmate.wasm");
    return s;
  }

  constructor({ canvas, onLine = () => {}, onState = () => {} }) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.img = this.ctx.createImageData(240, 240);
    this.onLine = onLine;
    this.onState = onState;
    this.speed = 1;
    this.linked = true;
    this.voice = false;
    this.weather = { temp: 11, code: 3, day: 1, hi: 13, lo: 7 };
    this.tz = { rule: "PST8PDT,M3.2.0,M11.1.0", name: "SEATTLE", iana: "America/Los_Angeles", city: "Seattle" };
    this.music = { state: "playing", title: "Study Session", artist: "Lo-fi Radio" };
    this.posture = "good";
    this.calTimer = null;
    this.mode = "home";
    this.t = 1000;
    this.epochOffsetMs = 0;          // keeps the robot's clock in step with accelerated time
    this.lastHb = 0;
    this.lastSeen = 0;
    this.running = false;
  }

  async load(url) {
    const env = { js_sin: Math.sin, js_cos: Math.cos };
    const res = await fetch(url);
    const { instance } = await WebAssembly.instantiate(await res.arrayBuffer(), { env });
    this.x = instance.exports;
    this.x.__wasm_call_ctors();
    this.x.dm_init(this.t);
    this.bindInput();
    for (let i = 0; i < 40; i++) { this.t += 10; this.x.dm_tick(this.t); }   // first frames, so the screen isn't blank
    this.pumpSerial();
    this.draw();
  }

  // ---------------------------------------------------------------- serial
  send(line, quiet = false) {
    const bytes = new TextEncoder().encode(line + "\0");
    const p = this.x.malloc(bytes.length);
    new Uint8Array(this.x.memory.buffer, p, bytes.length).set(bytes);
    this.x.dm_serial_send(p);
    if (!quiet) this.onLine("in", line);
  }
  pumpSerial() {
    const n = this.x.dm_serial_length();
    if (!n) return;
    const text = new TextDecoder().decode(new Uint8Array(this.x.memory.buffer, this.x.dm_serial_buffer(), n));
    this.x.dm_serial_clear();
    for (const line of text.split("\n")) if (line) this.handle(line);
  }
  now() { return Date.now() + this.epochOffsetMs; }
  pushState() {
    this.send(`EPOCH:${Math.floor(this.now() / 1000)}`);
    this.send(`TZ:${this.tz.rule}|${this.tz.name}`);
    this.send(`LOC:${this.tz.city}`);
    this.pushWeather();
  }
  pushWeather() {
    const w = this.weather;
    this.send(`W:${w.temp.toFixed(1)},${w.code},${w.day},${w.hi.toFixed(1)},${w.lo.toFixed(1)}`);
  }
  pushMusic() {
    this.send(`MUS:${this.music.state}`);
    if (this.music.state !== "none") this.send(`MT:${this.music.title}|${this.music.artist}`);
  }

  // robot -> laptop, mirroring companion/deskmate.py App.on_line
  handle(line) {
    if (line !== "EVT:hb") this.onLine("out", line);
    if (!this.linked || !line.startsWith("EVT:")) return;
    const body = line.slice(4);
    const i = body.indexOf(":");
    const key = i < 0 ? body : body.slice(0, i);
    const val = i < 0 ? "" : body.slice(i + 1);
    if (key === "hello" || key === "need") this.pushState();
    else if (key === "say") this.speak(val, false);
    else if (key === "sayx") this.speak(val.split("|").slice(1).join("|"), true);
    else if (key === "mode") {
      this.mode = val;
      if (val !== "work") this.stopCamera();
      if (val === "music") this.pushMusic();
      this.onState(this);
    } else if (key === "media") {
      if (val === "toggle") this.music.state = this.music.state === "playing" ? "paused" : "playing";
      if (val === "next" || val === "prev") this.music.title = val === "next" ? "Next Track" : "Study Session";
      this.pushMusic();
    } else if (key === "cam") {
      if (val === "on" && this.mode === "work") this.startCamera();
      else if (val === "off") this.stopCamera();
      else if (val === "recal") this.startCamera(true);
    }
  }

  speak(text, angry) {
    if (!this.voice || !("speechSynthesis" in window) || !text) return;
    const u = new SpeechSynthesisUtterance(text);
    u.rate = angry ? 1.15 : 1;
    u.pitch = angry ? 1.1 : 1;
    speechSynthesis.speak(u);
  }

  // Simulated camera: same messages the real posture engine sends (CAM, CAL, PS)
  startCamera(recal = false) {
    this.stopCamera(true);
    this.camOn = true;
    this.send("CAM:on");
    if (recal) this.send("CAL:0");
    let pct = 0;
    this.calTimer = setInterval(() => {
      pct += 10;
      this.send("PS:seen", true);
      if (pct >= 100) { clearInterval(this.calTimer); this.calTimer = null; this.send("CAL:done"); }
      else this.send(`CAL:${pct}`);
    }, 1000 / Math.max(1, Math.min(this.speed, 10)));
    this.onState(this);
  }
  stopCamera(silent = false) {
    if (this.calTimer) clearInterval(this.calTimer);
    this.calTimer = null;
    if (this.camOn && !silent) this.send("CAM:off");
    this.camOn = false;
    this.badAt = this.okAt = null;
    this.flagged = false;
    this.onState(this);
  }
  // Mirrors the companion's PostureEngine timing: a slouch must last 45 s before PS:bad,
  // and 4 s of good posture sends PS:ok (only after an alert).
  setPosture(good) {
    if (!this.camOn) return false;
    this.posture = good ? "good" : "slouch";
    if (good) { this.badAt = null; this.okAt = this.flagged ? this.t + 4000 : null; }
    else { this.okAt = null; this.badAt = this.t + 45000; }
    return true;
  }
  postureTick() {
    if (this.badAt && this.t >= this.badAt) { this.badAt = this.t + 60000; this.flagged = true; this.send("PS:bad"); }
    if (this.okAt && this.t >= this.okAt) { this.okAt = null; this.flagged = false; this.send("PS:ok"); }
  }

  // ---------------------------------------------------------------- controls
  setWeather(w) { Object.assign(this.weather, w); if (this.linked) this.pushWeather(); }
  setLinked(on) {
    this.linked = on;
    if (on) { this.send("HELLO"); this.pushState(); } else this.stopCamera(true);
  }
  skip(ms) {                                 // jump ahead in robot time (e.g. to the next reminder)
    const end = this.t + ms;
    while (this.t < end) { this.t += 250; this.x.dm_tick(this.t); this.pumpSerial(); }
    this.epochOffsetMs += ms;
    if (this.linked) this.send(`EPOCH:${Math.floor(this.now() / 1000)}`, true);
  }

  bindInput() {
    const pos = (e) => {
      const r = this.canvas.getBoundingClientRect();
      return [Math.round(((e.clientX - r.left) / r.width) * 240), Math.round(((e.clientY - r.top) / r.height) * 240)];
    };
    this.canvas.addEventListener("pointerdown", (e) => { this.canvas.setPointerCapture(e.pointerId); this.down = true; this.x.dm_touch(1, ...pos(e)); });
    this.canvas.addEventListener("pointermove", (e) => { if (this.down) this.x.dm_touch(1, ...pos(e)); });
    const up = (e) => { if (!this.down) return; this.down = false; this.x.dm_touch(0, ...pos(e)); };
    this.canvas.addEventListener("pointerup", up);
    this.canvas.addEventListener("pointercancel", up);
  }

  // ---------------------------------------------------------------- main loop
  start() {
    if (this.running) return;
    this.running = true;
    let last = performance.now();
    const frame = (now) => {
      if (!this.running) return;
      let dt = Math.min(100, now - last) * this.speed;
      last = now;
      const step = 10;
      while (dt > 0) {
        this.t += step; dt -= step;
        this.x.dm_tick(this.t);
        if (this.speed > 1) this.epochOffsetMs += step * (1 - 1 / this.speed);
        if (this.linked && this.t - this.lastHb > 2000) { this.lastHb = this.t; this.send("HB", true); }
        if (this.camOn && this.t - this.lastSeen > 2000) { this.lastSeen = this.t; this.send("PS:seen", true); }
        if (this.camOn) this.postureTick();
        if (this.mode === "music" && this.linked && this.t % 4000 < step) this.pushMusic();
      }
      this.pumpSerial();
      this.draw();
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }
  stop() { this.running = false; }

  draw() {
    const fb = new Uint16Array(this.x.memory.buffer, this.x.dm_framebuffer(), 240 * 240);
    const d = this.img.data;
    const bl = this.x.dm_backlight() / 255;
    for (let i = 0, j = 0; i < fb.length; i++, j += 4) {
      const v = fb[i];
      d[j] = (((v >> 11) & 31) * 255 / 31) * bl;
      d[j + 1] = (((v >> 5) & 63) * 255 / 63) * bl;
      d[j + 2] = ((v & 31) * 255 / 31) * bl;
      d[j + 3] = 255;
    }
    this.ctx.putImageData(this.img, 0, 0);
  }
}
