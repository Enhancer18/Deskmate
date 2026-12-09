// Boots the WebAssembly firmware in Node and checks the handshake and that a frame was drawn.
import { readFileSync } from "node:fs";
const bytes = readFileSync(new URL("./deskmate.wasm", import.meta.url));
const { instance } = await WebAssembly.instantiate(bytes, { env: { js_sin: Math.sin, js_cos: Math.cos } });
const x = instance.exports;
x.__wasm_call_ctors();
x.dm_init(1000);
const send = (s) => { const b = new TextEncoder().encode(s + "\0"); const p = x.malloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); x.dm_serial_send(p); };
for (const l of ["HELLO", "EPOCH:1797036480", "TZ:PST8PDT,M3.2.0,M11.1.0|SEATTLE", "W:10.4,3,1,12,7"]) send(l);
let t = 1000;
for (let i = 0; i < 200; i++) x.dm_tick((t += 10));
const out = new TextDecoder().decode(new Uint8Array(x.memory.buffer, x.dm_serial_buffer(), x.dm_serial_length()));
const fb = new Uint16Array(x.memory.buffer, x.dm_framebuffer(), 240 * 240);
const colours = new Set(fb).size;
const ok = out.includes("EVT:hello") && out.includes("EVT:mode:home") && x.dm_flush_count() > 10 && colours > 20;
console.log(ok ? "OK" : "FAIL", { flushes: x.dm_flush_count(), colours, lines: out.split("\n").filter(Boolean).slice(0, 6) });
process.exit(ok ? 0 : 1);
