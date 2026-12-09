// DESKMATE host runtime: builds the unmodified firmware together with the shim and exposes
// a tiny C API used by the desktop renderer (simulator/native) and the browser (simulator/web).
#include "Arduino_GFX_Library.h"
#include "Wire.h"
#include "Preferences.h"

// ------------------------------------------------------------------ virtual hardware state
static uint32_t g_now_ms = 0;
static bool g_touch = false; static int g_tx = 120, g_ty = 120;
static int g_backlight = 255;
uint16_t dm_panel[240 * 240];
uint32_t dm_flushes = 0;

uint32_t millis() { return g_now_ms; }
uint32_t micros() { return g_now_ms * 1000u; }
void pinMode(int, int) {}
int digitalRead(int pin) { return (pin == 44 && g_touch) ? LOW : HIGH; }   // TOUCH_INT is active-low
void randomSeed(unsigned long) {}
void ledcSetup(int, int, int) {}
void ledcAttachPin(int, int) {}
void ledcWrite(int, int duty) { g_backlight = duty; }

// ------------------------------------------------------------------ Serial
HostSerial Serial;
static char g_rx[8192]; static int g_rxHead = 0, g_rxTail = 0;
static char g_tx_buf[32768]; static int g_txLen = 0;
int HostSerial::available() { return (g_rxHead - g_rxTail + (int)sizeof(g_rx)) % (int)sizeof(g_rx); }
int HostSerial::read() {
  if (g_rxHead == g_rxTail) return -1;
  char c = g_rx[g_rxTail]; g_rxTail = (g_rxTail + 1) % (int)sizeof(g_rx); return (uint8_t)c;
}
void HostSerial::println(const char *s) {
  int n = (int)strlen(s);
  if (g_txLen + n + 2 >= (int)sizeof(g_tx_buf)) g_txLen = 0;          // host fell behind: drop, like a full USB buffer
  memcpy(g_tx_buf + g_txLen, s, n); g_txLen += n; g_tx_buf[g_txLen++] = '\n'; g_tx_buf[g_txLen] = 0;
}

// ------------------------------------------------------------------ Wire (touch controller)
HostWire Wire;
static uint8_t g_i2c[5]; static int g_i2cPos = 5;
int HostWire::requestFrom(uint8_t addr, uint8_t n) {
  if (addr != 0x2E || n != 5) return 0;
  g_i2c[0] = g_touch ? 1 : 0; g_i2c[1] = 0; g_i2c[2] = (uint8_t)g_tx; g_i2c[3] = 0; g_i2c[4] = (uint8_t)g_ty;
  g_i2cPos = 0; return 5;
}
int HostWire::read() { return g_i2cPos < 5 ? g_i2c[g_i2cPos++] : 0; }

// ------------------------------------------------------------------ POSIX TZ engine
// Supports the rule strings DESKMATE uses, e.g. "PST8PDT,M3.2.0,M11.1.0", "IST-5:30",
// "CET-1CEST,M3.5.0,M10.5.0/3", "<+08>-8".
struct TzRule { int m, w, d, secs; };
struct Tz { long stdOff, dstOff; bool hasDst; TzRule start, end; };
static char g_tzStr[64] = "UTC0";
static Tz g_tz = {0, 0, false, {0, 0, 0, 0}, {0, 0, 0, 0}};

static long daysFromCivil(long y, unsigned m, unsigned d) {
  y -= m <= 2; long era = (y >= 0 ? y : y - 399) / 400; unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1; unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (long)doe - 719468;
}
static void civilFromDays(long z, int *y, int *m, int *d) {
  z += 719468; long era = (z >= 0 ? z : z - 146096) / 146097; unsigned doe = (unsigned)(z - era * 146097);
  unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; long yy = (long)yoe + era * 400;
  unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100); unsigned mp = (5 * doy + 2) / 153;
  *d = (int)(doy - (153 * mp + 2) / 5 + 1); *m = (int)(mp < 10 ? mp + 3 : mp - 9); *y = (int)(yy + (*m <= 2));
}
static const char *skipName(const char *p) {
  if (*p == '<') { while (*p && *p != '>') p++; return *p ? p + 1 : p; }
  while (*p && ((*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z'))) p++;
  return p;
}
static const char *parseHms(const char *p, long *secs) {          // [+-]hh[:mm[:ss]]
  int sign = 1; if (*p == '+') p++; else if (*p == '-') { sign = -1; p++; }
  long h = 0, m = 0, s = 0;
  while (*p >= '0' && *p <= '9') h = h * 10 + (*p++ - '0');
  if (*p == ':') { p++; while (*p >= '0' && *p <= '9') m = m * 10 + (*p++ - '0'); }
  if (*p == ':') { p++; while (*p >= '0' && *p <= '9') s = s * 10 + (*p++ - '0'); }
  *secs = sign * (h * 3600 + m * 60 + s); return p;
}
static const char *parseRule(const char *p, TzRule *r) {          // Mm.w.d[/time]
  r->secs = 7200;
  if (*p != 'M') return p; p++;
  r->m = (int)strtol(p, (char **)&p, 10); if (*p == '.') p++;
  r->w = (int)strtol(p, (char **)&p, 10); if (*p == '.') p++;
  r->d = (int)strtol(p, (char **)&p, 10);
  if (*p == '/') { long s; p = parseHms(p + 1, &s); r->secs = (int)s; }
  return p;
}
static void parseTz(const char *s) {
  Tz z = {0, 0, false, {3, 2, 0, 7200}, {11, 1, 0, 7200}};
  const char *p = skipName(s); long off = 0;
  p = parseHms(p, &off); z.stdOff = -off; z.dstOff = z.stdOff + 3600;   // POSIX offsets are west-positive
  if (*p && *p != ',') {
    p = skipName(p); z.hasDst = true;
    if (*p && *p != ',') { p = parseHms(p, &off); z.dstOff = -off; }
  }
  if (*p == ',') { p = parseRule(p + 1, &z.start); if (*p == ',') p = parseRule(p + 1, &z.end); }
  g_tz = z;
}
static long ruleLocalSecs(int year, const TzRule &r) {          // seconds since epoch, in local wall time
  static const int dim[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
  long first = daysFromCivil(year, (unsigned)r.m, 1);
  int wd1 = (int)((first % 7 + 11) % 7);                         // 1970-01-01 was a Thursday (4)
  int day = 1 + (r.d - wd1 + 7) % 7 + 7 * (r.w - 1);
  int n = dim[r.m - 1] + ((r.m == 2 && ((year % 4 == 0 && year % 100) || year % 400 == 0)) ? 1 : 0);
  while (day > n) day -= 7;
  return (first + day - 1) * 86400L + r.secs;
}
extern "C" int dm_setenv(const char *name, const char *value, int) {
  if (!strcmp(name, "TZ")) { strncpy(g_tzStr, value, sizeof(g_tzStr) - 1); g_tzStr[sizeof(g_tzStr) - 1] = 0; }
  return 0;
}
extern "C" void dm_tzset(void) { parseTz(g_tzStr); }
extern "C" struct tm *dm_localtime_r(const time_t *tp, struct tm *out) {
  long t = (long)*tp; long off = g_tz.stdOff; bool dst = false;
  if (g_tz.hasDst) {
    int y, m, d; civilFromDays((t + g_tz.stdOff) / 86400, &y, &m, &d);
    long s = ruleLocalSecs(y, g_tz.start) - g_tz.stdOff, e = ruleLocalSecs(y, g_tz.end) - g_tz.dstOff;
    dst = s < e ? (t >= s && t < e) : !(t >= e && t < s);
    if (dst) off = g_tz.dstOff;
  }
  long lt = t + off, days = lt / 86400, rem = lt % 86400;
  if (rem < 0) { rem += 86400; days--; }
  int y, m, d; civilFromDays(days, &y, &m, &d);
  memset(out, 0, sizeof(*out));
  out->tm_year = y - 1900; out->tm_mon = m - 1; out->tm_mday = d;
  out->tm_hour = (int)(rem / 3600); out->tm_min = (int)(rem / 60 % 60); out->tm_sec = (int)(rem % 60);
  out->tm_wday = (int)((days % 7 + 11) % 7); out->tm_yday = (int)(days - daysFromCivil(y, 1, 1)); out->tm_isdst = dst;
  return out;
}

// ------------------------------------------------------------------ the firmware, unmodified
#include "../../firmware/DESKMATE/DESKMATE.ino"

// ------------------------------------------------------------------ host API
extern "C" {
void dm_init(uint32_t now_ms) { g_now_ms = now_ms; setup(); }
void dm_tick(uint32_t now_ms) { g_now_ms = now_ms; loop(); }
uint16_t *dm_framebuffer(void) { return dm_panel; }
uint32_t dm_flush_count(void) { return dm_flushes; }
int dm_backlight(void) { return g_backlight; }
void dm_touch(int down, int x, int y) { g_touch = down != 0; g_tx = x < 0 ? 0 : (x > 239 ? 239 : x); g_ty = y < 0 ? 0 : (y > 239 ? 239 : y); }
void dm_serial_send(const char *line) {                         // laptop -> robot (one line, no newline needed)
  for (const char *p = line; *p; p++) { g_rx[g_rxHead] = *p; g_rxHead = (g_rxHead + 1) % (int)sizeof(g_rx); }
  g_rx[g_rxHead] = '\n'; g_rxHead = (g_rxHead + 1) % (int)sizeof(g_rx);
}
char *dm_serial_buffer(void) { return g_tx_buf; }              // robot -> laptop (newline-separated)
int dm_serial_length(void) { return g_txLen; }
void dm_serial_clear(void) { g_txLen = 0; g_tx_buf[0] = 0; }
// Draws just the pet with the firmware's own drawPet() on a key colour (used for the logo / docs).
void dm_render_pet(int face, int phones, int scarf, uint16_t key) {
  gfx->fillScreen(key);
  Pose p = newPose(30, 46); p.face = face; p.phones = phones != 0; p.scarf = scarf != 0; p.blink = false;
  petScale(4); drawPet(p); gfx->flush();
}
}
