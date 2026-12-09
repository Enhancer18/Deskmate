// ===== DESKMATE firmware v7 : Cozy Pixel Minimalism =====
// Board: XIAO ESP32-S3, Tools > PSRAM > OPI PSRAM. Library: GFX Library for Arduino.
// Keep dm_fonts.h in the same folder as this sketch.
// Home / Modes / World Clock (swipe). Modes: Work, Music, Chill, Lock-In. Settings = gear icon.
#include <stdarg.h>
#include <Arduino_GFX_Library.h>
#include <Wire.h>
#include <Preferences.h>
#include <time.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <ctype.h>
#include "dm_fonts.h"

struct Pose;
void drawToast(uint32_t now, int y = 176);

// ---------- YOUR SETTINGS ----------
#define HOME_TZ    "PST8PDT,M3.2.0,M11.1.0"
#define HOME_NAME  "Seattle"
#define NZ 5
const char *WC_NAME[NZ] = {"Seattle", "Hyderabad", "Bangkok", "Berlin", "Dallas"};
const char *WC_TZ[NZ] = {"PST8PDT,M3.2.0,M11.1.0", "IST-5:30", "ICT-7",
                         "CET-1CEST,M3.5.0,M10.5.0/3", "CST6CDT,M3.2.0,M11.1.0"};
#define BACKLIGHT        43
#define TOUCH_ADDR       0x2E
#define TOUCH_INT        44
#define TOUCH_USE_INT    1
#define TOUCH_FLIP_X     0
#define TOUCH_FLIP_Y     0
#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 2
#endif

Arduino_DataBus *bus = new Arduino_ESP32SPI(4, 2, 7, 9, GFX_NOT_DEFINED);
Arduino_GC9A01 *panel = new Arduino_GC9A01(bus, GFX_NOT_DEFINED, 0, true);
Arduino_Canvas *gfx = new Arduino_Canvas(240, 240, panel);

// ---------- design tokens ----------
#define COL(r,g,b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
const uint16_t K_MID = COL(23, 37, 45);      // midnight  #17252D
const uint16_t K_PANEL = COL(36, 53, 63);    // raised surface
const uint16_t K_PANEL2 = COL(50, 70, 82);   // pressed / selected surface
const uint16_t K_CREAM = COL(245, 235, 221); // primary text
const uint16_t K_TEXT2 = COL(190, 186, 176); // secondary text (contrast ~7:1 on midnight)
const uint16_t K_SAGE = COL(168, 201, 160);  // positive actions
const uint16_t K_PEACH = COL(233, 173, 145);
const uint16_t K_SKY = COL(145, 188, 214);   // focus
const uint16_t K_YEL = COL(234, 203, 128);   // gentle reminders
const uint16_t K_RED = COL(201, 114, 106);   // errors / destructive only
const uint16_t K_WARM = COL(44, 36, 36);     // break-time background
const uint16_t K_BLACK = 0x0000;
const uint16_t P_BODY = COL(255, 196, 168), P_SHADE = COL(238, 150, 140), P_OUT = COL(110, 55, 85);
const uint16_t P_CHEEK = COL(255, 120, 150), P_EYE = COL(45, 28, 60), C_PINK = COL(255, 130, 160), C_WHITE = 0xFFFF;
const uint16_t P_LEAF = COL(110, 220, 120), P_LEAF2 = COL(60, 160, 95), C_YELLOW = COL(255, 210, 60);
const uint16_t P_ICE = COL(170, 215, 255), P_ICE2 = COL(110, 165, 235);
// spacing scale 4/8/12/16; circular safe radius for content
#define S4 4
#define S8 8
#define S12 12
#define S16 16
#define SAFE_R 104

// ---------- types ----------
enum Mode : uint8_t { MD_HOME, MD_WORK, MD_MUSIC, MD_CHILL, MD_LOCK };
enum Scr : uint8_t { SC_HOME, SC_MODES, SC_WORLD, SC_SETCAT, SC_SETLIST, SC_PERM, SC_CALIB, SC_WORK, SC_WDETAIL,
                     SC_LMENU, SC_LDETAIL, SC_LCUSTOM, SC_LRUN };
enum RType : uint8_t { R_WATER, R_STRETCH, R_MOVE, R_EYES, R_POSTURE, R_SIT, R_PHONE, R_COFFEE, R_N };
enum LPhase : uint8_t { LP_FOCUS, LP_BREAK, LP_FLOW, LP_CELEB, LP_BDONE, LP_SUMMARY };
enum BtnId : uint8_t {
  B_NONE = 0, B_MWORK, B_MMUSIC, B_MCHILL, B_MLOCK, B_SETTINGS, B_HOME, B_BACK, B_DONE, B_SNOOZE, B_SKIP,
  B_PAUSE, B_EXIT, B_COFFEE, B_ALLOW, B_NOCAM, B_CAMICON, B_RECAL, B_CALSKIP, B_LSTART, B_LNEXT, B_LBREAK, B_LEND,
  B_LMINUS, B_LPLUS, B_BMINUS, B_BPLUS, B_DKEEP, B_DEND, B_DEXIT, B_LAGAIN, B_CONFIRM, B_CANCEL, B_MORE, B_BDONE, B_BLATER, B_MPREV, B_MPLAY, B_MNEXT,
  B_ROW = 60, B_ROWM = 100, B_ROWP = 130, B_LROW = 160, B_CAT = 175
};
struct Btn { int16_t x, y, w, h; uint8_t id; };
struct Tech { const char *name, *sub, *about1, *about2, *about3; uint8_t work, brk, longBrk, cycles; bool flow; };
struct Cfg {
  uint8_t bright; bool quotes, h24, sound, reduce, phone, streak, autoBreak;
  uint8_t water, stretch, move, eyes, cutoff, camPerm, defTech;
};
struct SRow { char lab[22]; char val[16]; uint8_t kind; bool on; };
struct Rem { uint32_t dueAt, snoozeUntil; bool pend; };
struct SkyPal { uint16_t a, b, c; };
struct EnvPal { SkyPal sky; uint16_t hill, hill2, grass, soil, text, cloud; };

// ---------- state ----------
Preferences prefs;
Cfg cfg = {75, true, true, true, false, false, false, true, 3, 5, 6, 10, 14, 0, 0};
const uint8_t OPT_WATER[7] = {3, 10, 20, 30, 45, 60, 90};
const uint8_t OPT_STRETCH[6] = {5, 15, 30, 45, 60, 90};
const uint8_t OPT_MOVE[6] = {6, 15, 30, 45, 60, 90};
const uint8_t OPT_EYES[5] = {10, 15, 20, 30, 45};
Mode mode = MD_HOME;
Scr scr = SC_HOME, scrBack = SC_HOME;
bool dnd = false;
int setCat = 0;

uint32_t epochBase = 0, epochMs = 0; bool timeOk = false;
char homeTz[64] = HOME_TZ; char homeName[20] = HOME_NAME;
int hh = 0, mm = 0, ss = 0; long homeDay = 0; uint32_t lastClockEpoch = 0;
int wcH[NZ], wcM[NZ], wcD[NZ];

bool wxHave = false; float wxT = 0, wxHi = 0, wxLo = 0; int wxCode = 0, wxDay = -1; uint32_t wxAt = 0;
char locName[24] = "Seattle";

uint32_t lastRx = 0, lastHb = 0, lastNeed = 0; bool everLinked = false;
bool camWanted = false; char camState[8] = "off"; int calPct = -1; bool calDone = false, calSkipped = false;
uint32_t lastSeen = 0, lastLow = 0; bool postureBad = false, userAway = false; uint32_t awayAt = 0, calDoneAt = 0;

uint32_t wStart = 0, wPausedAt = 0, wPausedTotal = 0; bool wPaused = false; int coffeeCount = 0;
uint32_t drinkUntil = 0; int cutoffDay = -1;

const Tech TECH[7] = {
  {"Pomodoro", "25 min focus / 5 min break", "Short focused sprints with", "regular breaks. After four", "rounds you earn a long break.", 25, 5, 15, 4, false},
  {"Deep Work", "50 min focus / 10 min break", "One longer stretch for", "demanding work that needs", "your full attention.", 50, 10, 10, 1, false},
  {"Extended Focus", "90 min focus / 20 min break", "A full ultradian cycle.", "Best for big creative or", "technical tasks.", 90, 20, 20, 1, false},
  {"52/17 Method", "52 min focus / 17 min break", "A research-inspired rhythm:", "work 52 minutes, then rest", "17 before the next round.", 52, 17, 17, 1, false},
  {"Flowtime", "Flexible focus", "No timer pressure. Stay as", "long as you are in flow, then", "tap break. Rest adapts.", 0, 0, 0, 1, true},
  {"Quick Start", "5 min, just begin", "A tiny five-minute sprint", "to get unstuck. Easy to", "start, easy to extend.", 5, 1, 1, 1, false},
  {"Custom", "Choose your own", "Set your own focus and", "break length with the plus", "and minus buttons.", 25, 5, 5, 1, false}};
int techIdx = 0, customWork = 25, customBreak = 5, lRound = 1; uint8_t lPhase = LP_FOCUS;
uint32_t lStart = 0, lEnd = 0, lPausedAt = 0, lCelebAt = 0, lWorkMs = 0, lTotalMs = 0; bool lPaused = false, lActive = false;
int lockSessions = 0, lockMinutes = 0, lockStreak = 0; long lockDay = -1, streakDay = -1;
int sessRounds = 0;

Rem rem[R_N]; uint8_t nag[R_N] = {0}, activeLvl = 0, bannerLvl = 0;   // nag = times shown since the last Done; level 0 friendly, 1 firm, 2 cross
int activeR = -1, activeShown = 0; uint32_t activeDeadline = 0, gapUntil = 0, postureCool = 0;
uint32_t eyeEnd = 0, missedUntil = 0, sitSince = 0;
int bannerR = -1; uint32_t bannerUntil = 0;                       // gentle in-focus nudge (never a full overlay)
int quoteIdx = -1; uint32_t quoteUntil = 0, nextQuote = 20000;
uint32_t calEnter = 0; uint8_t musicErr = 0;                    // musicErr: 1 = laptop has no media control installed
uint8_t musicState = 0;                                          // 0 no session, 1 paused, 2 playing (reported by the laptop)
char mTitle[30] = "", mArtist[24] = ""; uint32_t mAt = 0, mTitleAt = 0;
const uint8_t PRIO[R_N] = {R_COFFEE, R_WATER, R_POSTURE, R_EYES, R_STRETCH, R_MOVE, R_SIT, R_PHONE};
const char *R_TITLE[R_N] = {"Water break?", "Let's stretch!", "Move break", "Eye break", "Posture reset", "Stand up?", "Phone break?", "Coffee cutoff"};
const char *R_HINT[R_N] = {"A few sips keep you going.", "Reach up high for a moment.", "Let's move a little.", "Give your eyes a break.",
                           "Time to reset your posture.", "You've been sitting a while.", "Let's get back to it.", "Water might be better now."};
const char *R_ANGRY_T[R_N] = {"Water. Now!", "Stretch. Now!", "Up! Move!", "Rest. Now!", "Sit up!", "Stand up!", "Phone down!", "No more coffee!"};
const char *R_ANGRY_H = "I asked three times!";
const char *R_ANGRY_SAY[R_N] = {"Hey! I asked three times. Drink some water, right now!", "Hey! That's enough sitting. Stretch, right now!",
  "Up, up, up! I asked three times. Stand up and move!", "Hey! Close your eyes and rest them. I'm not asking again!", "Sit up straight! I've said it three times!",
  "Hey! Stand up right now. I asked three times!", "Phone down! I've asked three times!", "No more coffee! Have some water, please!"};
const char *R_SAY[R_N] = {"Time to drink some water!", "Time for a quick stretch.", "Stand up and move around for a couple of minutes.",
  "Look at something twenty feet away for twenty seconds.", "Time to reset your posture.", "You have been sitting for a long time. Stand up and reset.",
  "Maybe put the phone down for now.", "It is past your coffee cutoff. Try water instead."};
const char *R_KEY[R_N] = {"water", "stretch", "move", "eyes", "posture", "sit", "phone", "coffee"};

char toast[32] = ""; uint32_t toastUntil = 0;
float gazeX = 0, gazeY = 0, gazeTX = 0, gazeTY = 0; uint32_t lastTouchGaze = 0, nextDrift = 0;
uint32_t nextBlink = 3000, blinkStart = 0; bool blinking = false;
int moodFace = -1; uint32_t moodUntil = 0;
float petX = 30; int petAct = 0; uint32_t petNext = 12000, petActUntil = 0, petLast = 0;
int tapCount = 0; uint32_t tapWindow = 0;

Btn btns[32]; int nBtn = 0; uint8_t pressedId = 0, flashId = 0; uint32_t flashUntil = 0;
bool touchDown = false; int sx, sy, lx_, ly_, lastY; char axis = 0; uint32_t touchStart = 0, lastTouchSeen = 0, lastTouchPoll = 0;
float scrollY = 0, scrollV = 0; int scrollMax = 0; int dlg = 0; uint32_t lastDraw = 0;
int selTech = 0; uint32_t resetArm = 0;
char lineBuf[200]; int lineLen = 0;
EnvPal envCur, envTgt; bool envInit = false; int envKey = -1;
float SN[360], CS[360];

// ---------- helpers ----------
static inline int imin(int a, int b) { return a < b ? a : b; }
static inline int imax(int a, int b) { return a > b ? a : b; }
static inline bool due(uint32_t now, uint32_t t) { return (int32_t)(now - t) >= 0; }
// Serial output that can never stall the screen: if the laptop app is not running (nobody reads the USB port), the buffer fills
// and a normal Serial.print would block every frame. These drop the line instead, so the touchscreen always stays responsive.
void txLine(const char *s) { if (Serial.availableForWrite() < (int)strlen(s) + 2) return; Serial.println(s); }
void txf(const char *fmt, ...) {
  char b[140]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof(b), fmt, a); va_end(a);
  int l = strlen(b); while (l && (b[l - 1] == '\n' || b[l - 1] == '\r')) b[--l] = 0; txLine(b);
}
uint16_t mix(uint16_t a, uint16_t b, int t) {
  int ar = (a >> 11) & 31, ag = (a >> 5) & 63, ab = a & 31, br = (b >> 11) & 31, bg = (b >> 5) & 63, bb = b & 31;
  return (uint16_t)(((ar + (br - ar) * t / 100) << 11) | ((ag + (bg - ag) * t / 100) << 5) | (ab + (bb - ab) * t / 100));
}
long civilDays(int y, int m, int d) {
  y -= m <= 2; long era = (y >= 0 ? y : y - 399) / 400; unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1; unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097L + (long)doe - 719468;
}
uint8_t nextOpt(const uint8_t *a, int n, uint8_t cur) { for (int i = 0; i < n; i++) if (a[i] == cur) return a[(i + 1) % n]; return a[0]; }
void toastSet(const char *t, uint32_t ms) { strncpy(toast, t, sizeof(toast) - 1); toast[sizeof(toast) - 1] = 0; toastUntil = millis() + ms; }
void setMood(int face, uint32_t ms) { moodFace = face; moodUntil = millis() + ms; }
int halfW(int y) { int dy = y - 120; int v = 120 * 120 - dy * dy; return v > 0 ? (int)sqrtf((float)v) : 0; }   // half chord at height y

// ---------- typography ----------
enum { FN_SM, FN_BTN, FN_HEAD, FN_CLOCK, FN_BIG, FN_PIX };
GFXfont *fontPtr(int f) { switch (f) { case FN_SM: return &F11_font; case FN_BTN: return &F13_font; case FN_HEAD: return &F16_font; case FN_CLOCK: return &F26_font; case FN_BIG: return &F40_font; } return NULL; }
int fontCap(int f) { switch (f) { case FN_SM: return F11_CAP; case FN_BTN: return F13_CAP; case FN_HEAD: return F16_CAP; case FN_CLOCK: return F26_CAP; case FN_BIG: return F40_CAP; } return 14; }
int textW(int f, const char *s) {
  int w = 0; GFXfont *g = fontPtr(f);
  for (; *s; s++) {
    if (!g) w += 12; else if ((uint8_t)*s >= g->first && (uint8_t)*s <= g->last) w += g->glyph[(uint8_t)*s - g->first].xAdvance; else w += 5;
  }
  return w;
}
// baseline-anchored text; pixel font (FN_PIX) is the pet's voice, y = top
void drawText(int f, const char *s, int x, int base, uint16_t col) {
  GFXfont *g = fontPtr(f);
  gfx->setFont(g); gfx->setTextColor(col);
  if (!g) { gfx->setTextSize(2); gfx->setCursor(x, base); } else gfx->setCursor(x, base);
  gfx->print(s); gfx->setFont(NULL);
}
void ctext(int f, const char *s, int cx, int base, uint16_t col) { drawText(f, s, cx - textW(f, s) / 2, base, col); }
void rtext(int f, const char *s, int xr, int base, uint16_t col) { drawText(f, s, xr - textW(f, s), base, col); }
int PXs = 4, OXs = 0, OYs = 0;     // pixel size of one sprite cell and origin (mini pets use 2 or 3)
static inline void cell(int x, int y, uint16_t c) { gfx->fillRect(OXs + x * PXs, OYs + y * PXs, PXs, PXs, c); }
static inline void cellsRect(int x, int y, int w, int h, uint16_t c) { gfx->fillRect(OXs + x * PXs, OYs + y * PXs, w * PXs, h * PXs, c); }
const int8_t BODY_N[14] = {4, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 7, 6, 4};
const int8_t BODY_S[12] = {5, 7, 8, 9, 9, 9, 9, 9, 9, 8, 7, 5};
const int8_t BODY_T[16] = {3, 5, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 6, 5, 3};

struct Pose {
  int x, g, mode, armL, armR, foot, face, ex, ey; bool blink; int tint; bool glasses, scarf, hat, phones, breath;
};

void pxHeart(int x, int y, uint16_t col) {
  static const char *h[4] = {".X.X.", "XXXXX", ".XXX.", "..X.."};
  for (int r = 0; r < 4; r++) for (int k = 0; k < 5; k++) if (h[r][k] == 'X') cell(x + k, y + r, col);
}
void pxPlus(int x, int y, uint16_t col) { cell(x, y, col); cell(x - 1, y, col); cell(x + 1, y, col); cell(x, y - 1, col); cell(x, y + 1, col); }
void pxFlower(int x, int y, uint16_t petal) { cell(x, y - 1, petal); cell(x - 1, y, petal); cell(x + 1, y, petal); cell(x, y + 1, petal); cell(x, y, C_YELLOW); }
void pxZ(int x, int y, uint16_t col) { cellsRect(x, y, 3, 1, col); cell(x + 1, y + 1, col); cellsRect(x, y + 2, 3, 1, col); }
void pxCloud(int x, int y, uint16_t col) { cellsRect(x + 2, y, 5, 1, col); cellsRect(x, y + 1, 9, 1, col); cellsRect(x + 1, y + 2, 7, 1, col); }
void pxDisc(int cx, int cy, int r, uint16_t col) {
  for (int dy = -r; dy <= r; dy++) for (int dx = -r; dx <= r; dx++) if (dx * dx + dy * dy <= r * r + 1) cell(cx + dx, cy + dy, col);
}
void pxNote(int x, int y, uint16_t col) {
  cellsRect(x + 1, y, 1, 4, col); cell(x + 2, y, col); cell(x + 2, y + 1, col); cellsRect(x, y + 4, 2, 2, col);
}
void limb(int x, int y, int w, int h, uint16_t body) { cellsRect(x - 1, y - 1, w + 2, h + 2, P_OUT); cellsRect(x, y, w, h, body); }
void drawArm(int c, int T, int n, int hw, int side, int pos, uint16_t body) {
  int my = T + n / 2;
  if (pos == 0)      limb(side < 0 ? c - hw - 3 : c + hw + 1, my - 1, 2, 3, body);
  else if (pos == 1) limb(side < 0 ? c - hw - 5 : c + hw + 1, my - 1, 4, 2, body);
  else               limb(side < 0 ? c - hw - 3 : c + hw + 1, my - 6, 2, 5, body);
}
void petEye(int x, int y, int face, bool right, bool blink) {
  uint16_t ink = P_EYE;
  if (face == 4) { cellsRect(x - 1, y + 2, 4, 1, ink); return; }
  if (face == 1 || (face == 7 && right)) { cell(x - 1, y + 2, ink); cell(x, y + 1, ink); cell(x + 1, y + 1, ink); cell(x + 2, y + 2, ink); return; }
  if (face == 5) { pxHeart(x - 1, y, C_PINK); return; }
  if (blink) { cellsRect(x, y + 2, 2, 1, ink); return; }
  int h = (face == 6) ? 4 : (face == 3 ? 2 : 3); int yy = (face == 3) ? y + 1 : y;
  cellsRect(x, yy, 2, h, ink); cell(x, yy, C_WHITE);
}

void drawPet(const Pose &p) {
  const int8_t *tb = p.mode == 1 ? BODY_S : (p.mode == 2 ? BODY_T : BODY_N);
  int n = p.mode == 1 ? 12 : (p.mode == 2 ? 16 : 14);
  int c = p.x, T = p.g - n, hw = tb[n / 2];
  int8_t w[16]; for (int r = 0; r < n; r++) w[r] = tb[r] + ((p.breath && r >= 3 && r < n - 2) ? 1 : 0);
  uint16_t body = p.tint ? P_ICE : P_BODY, shade = p.tint ? P_ICE2 : P_SHADE, hi = p.tint ? C_WHITE : COL(255, 232, 218);
  cellsRect(c - 5, p.g + (p.foot == 1 ? 0 : 1), 3, 1, P_OUT);
  cellsRect(c + 2, p.g + (p.foot == 2 ? 0 : 1), 3, 1, P_OUT);
  drawArm(c, T, n, hw, -1, p.armL, body); drawArm(c, T, n, hw, +1, p.armR, body);
  for (int r = 0; r < n; r++) cellsRect(c - w[r] - 1, T + r, 2 * w[r] + 2, 1, P_OUT);
  cellsRect(c - w[0], T - 1, 2 * w[0], 1, P_OUT); cellsRect(c - w[n - 1], T + n, 2 * w[n - 1], 1, P_OUT);
  for (int r = 0; r < n; r++) cellsRect(c - w[r], T + r, 2 * w[r], 1, body);
  for (int r = 3; r < n - 1; r++) cellsRect(c + w[r] - 2, T + r, 2, 1, shade);
  cellsRect(c - w[n - 1] + 1, T + n - 1, 2 * w[n - 1] - 2, 1, shade);
  cell(c - 5, T + 2, hi); cell(c - 6, T + 3, hi); cell(c - 6, T + 4, hi);
  int ey = T + n / 2 - 2 + p.ey, lx = c - 5 + p.ex, rx = c + 3 + p.ex, my = T + n / 2 + 2;
  uint16_t chk = (p.face == 3) ? COL(255, 70, 60) : P_CHEEK;
  cellsRect(c - 7, T + n / 2 + 1, 2, 1, chk); cellsRect(c + 5, T + n / 2 + 1, 2, 1, chk);
  petEye(lx, ey, p.face, false, p.blink); petEye(rx, ey, p.face, true, p.blink);
  if (p.face == 2) {
    cell(lx - 1, ey - 1, P_EYE); cell(lx, ey - 1, P_EYE); cell(lx + 1, ey - 2, P_EYE); cell(lx + 2, ey - 2, P_EYE);
    cell(rx + 2, ey - 1, P_EYE); cell(rx + 1, ey - 1, P_EYE); cell(rx, ey - 2, P_EYE); cell(rx - 1, ey - 2, P_EYE);
  }
  if (p.face == 3) {
    cell(lx - 1, ey - 2, P_EYE); cell(lx, ey - 2, P_EYE); cell(lx + 1, ey - 1, P_EYE); cell(lx + 2, ey - 1, P_EYE);
    cell(rx + 2, ey - 2, P_EYE); cell(rx + 1, ey - 2, P_EYE); cell(rx, ey - 1, P_EYE); cell(rx - 1, ey - 1, P_EYE);
  }
  switch (p.face) {
    case 0: cell(c - 3, my, P_EYE); cellsRect(c - 2, my + 1, 4, 1, P_EYE); cell(c + 2, my, P_EYE); break;
    case 1: case 5: case 7: cellsRect(c - 2, my, 4, 2, P_EYE); cellsRect(c - 1, my + 1, 2, 1, C_PINK); break;
    case 2: cell(c - 3, my + 1, P_EYE); cellsRect(c - 2, my, 4, 1, P_EYE); cell(c + 2, my + 1, P_EYE); break;
    case 3: cell(c - 3, my + 2, P_EYE); cellsRect(c - 2, my + 1, 4, 1, P_EYE); cell(c + 2, my + 2, P_EYE); break;
    case 4: cellsRect(c - 1, my + 1, 2, 1, P_EYE); break;
    case 6: cellsRect(c - 1, my, 2, 2, P_EYE); break;
  }
  if (p.glasses) {
    uint16_t k = COL(15, 15, 28);
    cellsRect(lx - 1, ey, 4, 3, k); cellsRect(rx - 1, ey, 4, 3, k); cellsRect(lx + 3, ey, rx - lx - 4, 1, k);
    cell(lx, ey, COL(150, 200, 255)); cell(rx, ey, COL(150, 200, 255));
  }
  if (p.scarf) {
    int sh = tb[n - 3];
    for (int k = -sh; k < sh; k++) cellsRect(c + k, T + n - 3, 1, 2, ((k + sh) / 2) % 2 ? COL(255, 90, 110) : COL(255, 190, 200));
    cellsRect(c + sh - 4, T + n - 1, 3, 2, COL(255, 90, 110));
  }
  if (p.phones) {                       // headphones: band + ear cups
    uint16_t band = COL(70, 70, 96), cup = COL(255, 90, 120);
    cell(c - 9, T + 3, band); cell(c - 9, T + 2, band); cell(c - 8, T + 1, band); cell(c - 6, T, band); cell(c - 5, T - 1, band);
    cell(c + 8, T + 3, band); cell(c + 8, T + 2, band); cell(c + 7, T + 1, band); cell(c + 5, T, band); cell(c + 4, T - 1, band);
    cellsRect(c - 5, T - 2, 10, 1, band);
    cellsRect(c - 11, T + 4, 3, 5, cup); cellsRect(c + 8, T + 4, 3, 5, cup);
    cellsRect(c - 11, T + 4, 1, 5, COL(180, 50, 85)); cellsRect(c + 10, T + 4, 1, 5, COL(180, 50, 85));
  }
  if (!p.hat) {
    cellsRect(c - 1, T - 4, 2, 3, P_LEAF2); cellsRect(c - 4, T - 4, 3, 2, P_LEAF); cellsRect(c + 1, T - 5, 3, 2, P_LEAF);
  }
}

Pose newPose(int x, int g) {
  Pose p; p.x = x; p.g = g; p.mode = 0; p.armL = 0; p.armR = 0; p.foot = 0; p.face = 0; p.ex = 0; p.ey = 0;
  p.blink = blinking; p.tint = 0; p.glasses = false; p.scarf = false; p.hat = false; p.phones = false; p.breath = false;
  return p;
}


// ---------- settings (persist across restarts) ----------
void loadCfg() {
  cfg.bright = prefs.getUChar("bright", 75); cfg.quotes = prefs.getBool("quotes", true); cfg.h24 = prefs.getBool("h24", true);
  cfg.sound = prefs.getBool("sound", true); cfg.reduce = prefs.getBool("reduce", false);
  cfg.phone = prefs.getBool("phone", false); cfg.streak = prefs.getBool("streak", false); cfg.autoBreak = prefs.getBool("autoB", true);
  cfg.water = prefs.getUChar("water", 3); cfg.stretch = prefs.getUChar("stretch", 5); cfg.move = prefs.getUChar("move", 6);
  cfg.eyes = prefs.getUChar("eyes", 10);
  if (prefs.getUChar("cfgv", 0) < 2) { cfg.water = 3; cfg.stretch = 5; cfg.move = 6; cfg.eyes = 10; prefs.putUChar("cfgv", 2); }   // one-time: demo intervals
  cfg.cutoff = prefs.getUChar("cutoff", 14); cfg.camPerm = prefs.getUChar("camPerm", 0);
  cfg.defTech = prefs.getUChar("defTech", 0); customWork = prefs.getUChar("cWork", 25); customBreak = prefs.getUChar("cBrk", 5);
  lockDay = prefs.getLong("lday", -1); lockSessions = prefs.getInt("lsess", 0); lockMinutes = prefs.getInt("lmin", 0);
  lockStreak = prefs.getInt("lstreak", 0); streakDay = prefs.getLong("sday", -1);
}
void saveCfg() {
  prefs.putUChar("bright", cfg.bright); prefs.putBool("quotes", cfg.quotes); prefs.putBool("h24", cfg.h24);
  prefs.putBool("sound", cfg.sound); prefs.putBool("reduce", cfg.reduce); prefs.putBool("phone", cfg.phone);
  prefs.putBool("streak", cfg.streak); prefs.putBool("autoB", cfg.autoBreak);
  prefs.putUChar("water", cfg.water); prefs.putUChar("stretch", cfg.stretch); prefs.putUChar("move", cfg.move);
  prefs.putUChar("eyes", cfg.eyes); prefs.putUChar("cutoff", cfg.cutoff); prefs.putUChar("camPerm", cfg.camPerm);
  prefs.putUChar("defTech", cfg.defTech); prefs.putUChar("cWork", (uint8_t)customWork); prefs.putUChar("cBrk", (uint8_t)customBreak);
}
void saveLock() {
  prefs.putLong("lday", lockDay); prefs.putInt("lsess", lockSessions); prefs.putInt("lmin", lockMinutes);
  prefs.putInt("lstreak", lockStreak); prefs.putLong("sday", streakDay);
}
void defaultsCfg() {
  cfg = {75, true, true, true, false, false, false, true, 3, 5, 6, 10, 14, 0, 0}; customWork = 25; customBreak = 5; saveCfg();
}
void applyBrightness() {
  int v = cfg.bright * 255 / 100;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(BACKLIGHT, v);
#else
  ledcWrite(0, v);
#endif
}
void initBacklight() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(BACKLIGHT, 5000, 8);
#else
  ledcSetup(0, 5000, 8); ledcAttachPin(BACKLIGHT, 0);
#endif
  applyBrightness();
}

// ---------- serial out ----------
void sendSettings() { txf("EVT:sound:%d\n", cfg.sound ? 1 : 0); txf("EVT:phone:%d\n", cfg.phone ? 1 : 0); }
void say(int t) { if (dnd || !cfg.sound) return; txf("EVT:say:%s\n", R_SAY[t]); }
void sayText(const char *s) { if (!dnd && cfg.sound) txf("EVT:say:%s\n", s); }
const char *modeName() {
  switch (mode) { case MD_WORK: return "work"; case MD_MUSIC: return "music"; case MD_CHILL: return "chill"; case MD_LOCK: return "lockin"; default: return "home"; }
}
bool camShouldRun() { return mode == MD_WORK && camWanted && !wPaused; }
void sendCamReq() { txf("EVT:cam:%s\n", camShouldRun() ? "on" : "off"); }
void sendState() { sendSettings(); txf("EVT:mode:%s\n", modeName()); sendCamReq(); }

// ---------- time ----------
uint32_t epochNow() { return epochBase + (millis() - epochMs) / 1000; }
float epochFrac() { return ((millis() - epochMs) % 1000) / 1000.0f; }
void setEpoch(uint32_t e) { epochBase = e; epochMs = millis(); timeOk = true; lastClockEpoch = 0; }
void refreshClocks() {
  if (!timeOk) return;
  uint32_t e = epochNow(); if (e == lastClockEpoch) return; lastClockEpoch = e;
  time_t t = (time_t)e; struct tm tm;
  setenv("TZ", homeTz, 1); tzset(); localtime_r(&t, &tm);
  hh = tm.tm_hour; mm = tm.tm_min; ss = tm.tm_sec; homeDay = civilDays(tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday);
  for (int i = 0; i < NZ; i++) {
    setenv("TZ", WC_TZ[i], 1); tzset(); localtime_r(&t, &tm);
    wcH[i] = tm.tm_hour; wcM[i] = tm.tm_min; wcD[i] = (int)(civilDays(tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday) - homeDay);
  }
  setenv("TZ", homeTz, 1); tzset();
  if (lockDay != homeDay) { lockDay = homeDay; lockSessions = 0; lockMinutes = 0; saveLock(); coffeeCount = 0; }
}

// ---------- weather environment ----------
int wxClass() {
  int c = wxCode;
  if (c <= 1) return 0;
  if (c == 2) return 1;
  if (c == 3) return 2;
  if (c == 45 || c == 48) return 3;
  if ((c >= 71 && c <= 77) || c == 85 || c == 86) return 5;
  if (c >= 51) return 4;
  return 2;
}
bool wxFresh() { return wxHave && (millis() - wxAt) < 3UL * 3600UL * 1000UL; }
bool isNight() {
  if (wxFresh() && wxDay >= 0) return wxDay == 0;
  return timeOk && (hh < 6 || hh >= 19);
}
// cls: 0 clear 1 partly 2 cloudy 3 fog 4 rain 5 snow 6 unavailable
int envClass() { return wxFresh() ? wxClass() : 6; }
EnvPal palFor(int cls, bool night) {
  EnvPal p;
  if (cls == 6) {   // neutral, calm
    if (night) p = {{COL(30, 38, 66), COL(40, 50, 82), COL(54, 64, 98)}, COL(44, 62, 84), COL(38, 54, 74), COL(56, 92, 90), COL(40, 70, 76), K_CREAM, COL(80, 92, 128)};
    else p = {{COL(150, 170, 200), COL(172, 190, 214), COL(196, 208, 226)}, COL(142, 168, 178), COL(128, 156, 166), COL(132, 176, 130), COL(96, 142, 112), K_CREAM, COL(226, 232, 242)};
    return p;
  }
  if (night) {
    p = {{COL(18, 26, 52), COL(26, 38, 72), COL(38, 52, 92)}, COL(34, 52, 78), COL(28, 44, 68), COL(50, 96, 92), COL(34, 70, 78), K_CREAM, COL(66, 80, 118)};
    if (cls == 4) p.sky = {COL(20, 28, 42), COL(28, 38, 56), COL(38, 50, 70)};
    return p;
  }
  switch (cls) {
    case 0: return {{COL(122, 184, 230), COL(158, 208, 238), COL(200, 230, 244)}, COL(150, 196, 168), COL(122, 176, 138), COL(132, 190, 122), COL(96, 150, 100), K_CREAM, COL(250, 252, 255)};
    case 1: return {{COL(130, 184, 224), COL(164, 206, 234), COL(204, 228, 242)}, COL(150, 192, 166), COL(124, 172, 138), COL(130, 184, 122), COL(94, 146, 100), K_CREAM, COL(246, 249, 253)};
    case 2: return {{COL(150, 164, 182), COL(170, 182, 198), COL(190, 200, 212)}, COL(146, 168, 160), COL(124, 150, 142), COL(122, 164, 116), COL(88, 130, 96), K_CREAM, COL(214, 220, 230)};
    case 3: return {{COL(180, 188, 198), COL(192, 198, 206), COL(204, 208, 214)}, COL(170, 182, 184), COL(156, 170, 174), COL(132, 164, 128), COL(100, 130, 108), K_CREAM, COL(226, 230, 236)};
    case 4: return {{COL(98, 112, 134), COL(114, 128, 150), COL(130, 144, 164)}, COL(104, 132, 130), COL(88, 114, 114), COL(92, 140, 100), COL(64, 106, 84), K_CREAM, COL(128, 138, 158)};
    default: return {{COL(172, 188, 208), COL(190, 202, 220), COL(212, 222, 236)}, COL(196, 208, 222), COL(178, 192, 208), COL(236, 242, 248), COL(196, 210, 228), COL(40, 58, 90), COL(250, 252, 255)};
  }
}
void envUpdate() {                  // eases palette over ~1 s when the weather changes
  int cls = envClass(); bool n = isNight(); int key = cls * 2 + (n ? 1 : 0);
  envTgt = palFor(cls, n);
  if (!envInit || cfg.reduce) { envCur = envTgt; envInit = true; envKey = key; return; }
  uint16_t *c = (uint16_t *)&envCur, *t = (uint16_t *)&envTgt;
  for (int i = 0; i < (int)(sizeof(EnvPal) / 2); i++) c[i] = mix(c[i], t[i], 40);
  envKey = key;
}
bool envDark() { return isNight() || envClass() == 4; }
uint16_t inkOnSky() { return envDark() ? K_CREAM : COL(30, 48, 62); }

// ---------- ring, icons ----------
void ringInit() { for (int i = 0; i < 360; i++) { float a = i * DEG_TO_RAD; SN[i] = sinf(a); CS[i] = cosf(a); } }
// smooth arc: angle from 12 o'clock, clockwise. thin continuous line with round ends.
void arc(int cx, int cy, int r, int a0, int a1, int th, uint16_t col) {
  int rr = th / 2;
  for (int a = a0; a <= a1; a++) { int i = ((a % 360) + 360) % 360; int x = cx + (int)lroundf(r * SN[i]), y = cy - (int)lroundf(r * CS[i]); if (rr < 1) gfx->drawPixel(x, y, col); else gfx->fillCircle(x, y, rr, col); }
}
void progressRing(float frac, uint16_t track, uint16_t prog, int r, int th) {
  int n = (int)(frac * 360.0f); if (n > 359) n = 359;
  arc(120, 120, r, 0, 359, th, track);
  if (n > 0) arc(120, 120, r, 0, n, th, prog);
}
void iconGear(int cx, int cy, uint16_t c, uint16_t bg) {
  for (int k = 0; k < 8; k++) { int a = k * 45; gfx->fillCircle(cx + (int)lroundf(8 * SN[a]), cy - (int)lroundf(8 * CS[a]), 2, c); }
  gfx->fillCircle(cx, cy, 6, c); gfx->fillCircle(cx, cy, 2, bg);
}
void iconHome(int cx, int cy, uint16_t c, uint16_t bg) {
  gfx->fillTriangle(cx - 9, cy, cx + 9, cy, cx, cy - 8, c); gfx->fillRect(cx - 6, cy, 12, 8, c); gfx->fillRect(cx - 2, cy + 3, 4, 5, bg);
}
void iconCam(int cx, int cy, uint16_t c, uint16_t bg, int state) {   // 0 active 1 paused 2 calibrating 3 unavailable 4 idle
  gfx->fillRoundRect(cx - 8, cy - 5, 16, 11, 3, c); gfx->fillCircle(cx, cy, 3, bg); gfx->fillRect(cx - 4, cy - 7, 5, 3, c);
  if (state == 1) { gfx->fillRect(cx + 4, cy - 12, 2, 6, K_YEL); gfx->fillRect(cx + 8, cy - 12, 2, 6, K_YEL); }
  else if (state == 2) arc(cx, cy, 12, 0, 270, 2, K_SKY);
  else if (state == 3) { gfx->drawLine(cx - 10, cy + 9, cx + 10, cy - 9, K_RED); gfx->drawLine(cx - 10, cy + 10, cx + 10, cy - 8, K_RED); }
  else if (state == 0) gfx->fillCircle(cx + 9, cy - 6, 3, K_SAGE);
}
void iconSun(int cx, int cy, uint16_t c) {
  gfx->fillCircle(cx, cy, 3, c);
  for (int k = 0; k < 8; k++) gfx->drawPixel(cx + (int)lroundf(6 * SN[k * 45]), cy - (int)lroundf(6 * CS[k * 45]), c);
}
void iconMoon(int cx, int cy, uint16_t c, uint16_t bg) { gfx->fillCircle(cx, cy, 5, c); gfx->fillCircle(cx + 3, cy - 2, 4, bg); }
void chevron(int cx, int cy, int dir, uint16_t c) {   // dir: -1 left, 1 right, 2 down, -2 up
  for (int t = -1; t <= 0; t++) {
    if (dir == -1) { gfx->drawLine(cx + 3, cy - 6 + t, cx - 3, cy + t, c); gfx->drawLine(cx - 3, cy + t, cx + 3, cy + 6 + t, c); }
    else if (dir == 2) { gfx->drawLine(cx - 6, cy - 3 + t, cx, cy + 3 + t, c); gfx->drawLine(cx, cy + 3 + t, cx + 6, cy - 3 + t, c); }
    else if (dir == -2) { gfx->drawLine(cx - 6, cy + 3 + t, cx, cy - 3 + t, c); gfx->drawLine(cx, cy - 3 + t, cx + 6, cy + 3 + t, c); }
    else if (dir == 1) { gfx->drawLine(cx - 3, cy - 6 + t, cx + 3, cy + t, c); gfx->drawLine(cx + 3, cy + t, cx - 3, cy + 6 + t, c); }
  }
}

// ---------- reusable UI components ----------
bool pressedNow(uint8_t id) { return id == pressedId || (id == flashId && !due(millis(), flashUntil)); }
void regBtn(uint8_t id, int x, int y, int w, int h) { if (nBtn < 32) btns[nBtn++] = {(int16_t)x, (int16_t)y, (int16_t)w, (int16_t)h, id}; }
// style 0 primary (sage), 1 secondary (panel), 2 quiet (no fill)
void button(uint8_t id, int x, int y, int w, int h, const char *label, int style, int font = FN_BTN) {
  regBtn(id, x, y, w, h);
  bool pr = pressedNow(id); int o = pr ? 1 : 0, r = imin(h / 2, 16);
  uint16_t fill = style == 0 ? K_SAGE : K_PANEL, tc = style == 0 ? K_MID : K_CREAM;
  if (pr) fill = style == 0 ? mix(K_SAGE, C_WHITE, 70) : K_PANEL2;
  if (style != 2 || pr) gfx->fillRoundRect(x + o, y + o, w - 2 * o, h - 2 * o, r, style == 2 ? K_PANEL : fill);
  ctext(font, label, x + w / 2, y + h / 2 + fontCap(font) / 2 + (pr ? 1 : 0), style == 2 ? K_TEXT2 : tc);
}
void iconButton(uint8_t id, int cx, int cy, int sz, int kind, uint16_t bg = K_PANEL) {
  int x = cx - sz / 2, y = cy - sz / 2; regBtn(id, x, y, sz, sz);
  bool pr = pressedNow(id); gfx->fillCircle(cx, cy, sz / 2 - (pr ? 2 : 0), pr ? K_PANEL2 : bg);
  switch (kind) { case 0: iconGear(cx, cy, K_CREAM, pr ? K_PANEL2 : bg); break; case 1: iconHome(cx, cy, K_CREAM, pr ? K_PANEL2 : bg); break;
    case 2: chevron(cx, cy, -1, K_CREAM); break; }
}
void toggleSwitch(int x, int y, bool on) {          // 36 x 20
  gfx->fillRoundRect(x, y, 36, 20, 10, on ? K_SAGE : K_PANEL2);
  gfx->fillCircle(on ? x + 26 : x + 10, y + 10, 7, on ? K_MID : K_TEXT2);
}
void drawDivider(int y, int hw) { gfx->fillRect(120 - hw, y, hw * 2, 1, K_PANEL); }
void wrapText(int f, const char *s, int maxW, int cx, int base, int lh, uint16_t col) {
  char line[64]; line[0] = 0; const char *p = s; int n = 0;
  while (*p) {
    const char *e = p; while (*e && *e != ' ') e++;
    char word[32]; int wl = imin((int)(e - p), 31); memcpy(word, p, wl); word[wl] = 0;
    char trial[96]; snprintf(trial, sizeof(trial), "%s%s%s", line, line[0] ? " " : "", word);
    if (textW(f, trial) > maxW && line[0]) { ctext(f, line, cx, base + n * lh, col); n++; snprintf(line, sizeof(line), "%s", word); }
    else snprintf(line, sizeof(line), "%s", trial);
    p = *e ? e + 1 : e;
  }
  if (line[0]) ctext(f, line, cx, base + n * lh, col);
}
int hitTest(int x, int y) {
  for (int i = nBtn - 1; i >= 0; i--) { const Btn &b = btns[i];
    if (x >= b.x - 6 && x <= b.x + b.w + 6 && y >= b.y - 6 && y <= b.y + b.h + 6) return b.id; }
  return 0;
}

// ---------- scene state ----------
struct Cloud { float x; int y; float v; int s; };
Cloud clouds[3] = {{30, 100, 3.0f, 3}, {150, 34, 2.0f, 2}, {200, 118, 4.0f, 3}};
struct Drop { int16_t x, y; };
Drop drops[14]; Drop flakes[16]; uint32_t lastEnv = 0, nextWink = 0;
bool skyBodies = true; int envCls = 6; bool envNight = false; float fogPh = 0;
bool breathOn = false; uint32_t breathAt = 0, hopUntil = 0, nextHop = 20000;

// protected zones: nothing animated may cross the time or the temperature
bool keepout(int x, int y) { return (y > 40 && y < 82 && x > 56 && x < 184) || (y > 176 && y < 206 && x > 76 && x < 164); }

void skyGradient(int y0, int y1) {
  for (int y = y0; y < y1; y++) {
    int hw = halfW(y); if (hw < 1) continue;
    int t = (y - 0) * 100 / 170; if (t > 100) t = 100;
    uint16_t c = t < 50 ? mix(envCur.sky.a, envCur.sky.b, t * 2) : mix(envCur.sky.b, envCur.sky.c, (t - 50) * 2);
    gfx->drawFastHLine(120 - hw, y, hw * 2, c);
  }
}
void hills(int base) {
  for (int x = 0; x < 240; x++) {
    int h2 = base - 14 + (int)(7.0f * sinf(x * 0.035f + 0.6f));
    int h1 = base - 4 + (int)(5.0f * sinf(x * 0.05f + 2.4f));
    gfx->drawFastVLine(x, h2, 240 - h2, envCur.hill2);
    gfx->drawFastVLine(x, h1, 240 - h1, envCur.hill);
  }
}
void ground(int y0) {
  gfx->fillRect(0, y0, 240, 240 - y0, envCur.grass);
  gfx->fillRect(0, y0 + 14, 240, 240 - y0 - 14, mix(envCur.grass, envCur.soil, 55));
  gfx->fillRect(0, y0, 240, 2, mix(envCur.grass, C_WHITE, 25));
  for (int x = 6; x < 240; x += 14) { gfx->drawPixel(x, y0 + 5 + (x * 7) % 6, mix(envCur.grass, envCur.soil, 60)); }
}
void plant(int x, int y, int kind) {          // 0 sprout bush, 1 small flower
  uint16_t g = envCur.soil, g2 = mix(envCur.soil, C_WHITE, 25);
  if (kind == 0) { gfx->fillRect(x - 1, y - 6, 2, 6, g); gfx->fillRect(x - 6, y - 9, 6, 3, g2); gfx->fillRect(x, y - 11, 6, 3, g2); gfx->fillRect(x - 4, y - 12, 3, 3, g); }
  else { gfx->fillRect(x, y - 7, 1, 7, g); gfx->fillRect(x - 2, y - 11, 5, 5, K_PEACH); gfx->fillRect(x - 1, y - 10, 3, 3, K_YEL); gfx->fillRect(x - 4, y - 4, 4, 2, g2); }
}
void pixCloud(int x, int y, int s, uint16_t c) {
  uint16_t sh = mix(c, envCur.sky.c, 40);
  gfx->fillRect(x + 2 * s, y, 5 * s, s, c); gfx->fillRect(x, y + s, 9 * s, s, c); gfx->fillRect(x + s, y + 2 * s, 7 * s, s, sh);
}
void drawMoon(int cx, int cy) { gfx->fillCircle(cx, cy, 9, COL(236, 226, 196)); gfx->fillCircle(cx + 5, cy - 3, 8, envCur.sky.a); }
void drawSun(int cx, int cy) {
  gfx->fillCircle(cx, cy, 11, K_YEL); gfx->fillCircle(cx, cy, 8, mix(K_YEL, C_WHITE, 40));
  for (int k = 0; k < 8; k++) { int a = k * 45; gfx->fillRect(cx + (int)lroundf(17 * SN[a]) - 1, cy - (int)lroundf(17 * CS[a]) - 1, 3, 3, K_YEL); }
}
void weatherLayer(uint32_t now) {
  float dt = (now - lastEnv) / 1000.0f; if (dt > 0.2f) dt = 0.2f; lastEnv = now;
  bool still = cfg.reduce;
  int cls = envCls;
  if (cls == 1 || cls == 2 || cls == 4 || cls == 6) {
    int nC = cls == 2 || cls == 4 ? 3 : (cls == 1 ? 2 : 1);
    uint16_t cc = cls == 4 ? mix(envCur.cloud, K_MID, 30) : envCur.cloud;
    if (cls == 6) cc = mix(envCur.cloud, envCur.sky.c, 40);
    for (int i = 0; i < nC; i++) {
      if (!still) { clouds[i].x += clouds[i].v * dt; if (clouds[i].x > 250) clouds[i].x = -clouds[i].s * 9 - 4; }
      pixCloud((int)clouds[i].x, clouds[i].y, clouds[i].s, cc);
    }
  }
  if (cls == 4) {                       // sparse rain
    for (int i = 0; i < 10; i++) {
      if (!still) { drops[i].y += (int)(70 * dt) + 1; if (drops[i].y > 190) { drops[i].y = 20 + (i * 13) % 40; drops[i].x = 24 + (i * 47 + (now >> 6)) % 192; } }
      if (drops[i].y < 20 || keepout(drops[i].x, drops[i].y)) continue;
      int hw = halfW(drops[i].y) - 6; if (abs(drops[i].x - 120) > hw) continue;
      gfx->fillRect(drops[i].x, drops[i].y, 1, 4, COL(170, 200, 228));
    }
  } else if (cls == 5) {                // sparse snow
    for (int i = 0; i < 12; i++) {
      if (!still) { flakes[i].y += (int)(16 * dt) + (i & 1); flakes[i].x += (i % 3) - 1 > 0 && (now >> 9) % 2 ? 1 : 0; if (flakes[i].y > 180) { flakes[i].y = 18; flakes[i].x = 30 + (i * 53 + (now >> 5)) % 180; } }
      if (keepout(flakes[i].x, flakes[i].y)) continue;
      if (abs(flakes[i].x - 120) > halfW(flakes[i].y) - 6) continue;
      gfx->fillRect(flakes[i].x, flakes[i].y, 2, 2, C_WHITE);
    }
  } else if (cls == 3) {                // fog: three soft, slowly drifting layers
    if (!still) fogPh += dt * 0.25f;
    for (int k = 0; k < 3; k++) {
      int y = 100 + k * 28 + (int)(3 * sinf(fogPh + k * 2)); int hw = halfW(y);
      uint16_t c = mix(envCur.sky.c, envCur.hill, 30 + k * 10);
      gfx->fillRoundRect(120 - hw + 6 + (int)(8 * sinf(fogPh * 0.7f + k)), y, hw * 2 - 20, 7, 3, c);
    }
  }
}
// Draws sky, hills, ground, weather. groundY: top of the grass. Returns nothing.
void drawEnvironment(uint32_t now, int groundY, bool showPlants) {
  envCls = envClass(); envNight = isNight(); envUpdate();
  skyGradient(0, groundY + 2);
  if (!skyBodies) {}
  else if (envNight) { if (envCls != 4 && envCls != 3) drawMoon(176, 62); }
  else if (envCls == 0 || envCls == 1) drawSun(176, 62);
  hills(groundY - 8);
  weatherLayer(now);
  ground(groundY);
  if (showPlants) { plant(54, groundY + 22, 0); plant(188, groundY + 20, 1); }
}

// ---------- pet helpers ----------
void petTick(uint32_t now) {
  if (!blinking && due(now, nextBlink)) { blinking = true; blinkStart = now; }
  if (blinking && now - blinkStart > 140) { blinking = false; nextBlink = now + 2600 + (now * 7) % 3200; }
  if (due(now, breathAt)) { breathOn = !breathOn; breathAt = now + 1700; }
  if (!cfg.reduce && due(now, nextHop)) { hopUntil = now + 420; nextHop = now + 22000 + (now * 13) % 14000; }
  if (due(now, nextDrift)) { gazeTX = ((int)(now % 5) - 2) * 0.5f; gazeTY = 0; nextDrift = now + 3500 + (now * 11) % 3000; }
  gazeX += (gazeTX - gazeX) * 0.15f;
}
Pose basePose(int cx, int g) {
  Pose p = newPose(cx, g); p.blink = blinking; p.breath = breathOn && !cfg.reduce;
  p.ex = gazeX > 0.4f ? 1 : (gazeX < -0.4f ? -1 : 0);
  if (moodUntil && !due(millis(), moodUntil)) p.face = moodFace; else p.face = 0;
  return p;
}
// sprite scale helper: set scale/origin so that cell(x,y) -> pixel
void petScale(int px) { PXs = px; OXs = 0; OYs = 0; }

// ---------- ring + time block ----------
void drawRing(uint32_t now, uint16_t track, uint16_t prog) {
  float f = (ss + epochFrac()) / 60.0f;
  progressRing(f, track, prog, 113, 3);
}
void fmtTime(char *b, int h, int m) {
  if (cfg.h24) snprintf(b, 12, "%02d:%02d", h, m);
  else snprintf(b, 12, "%d:%02d", h % 12 == 0 ? 12 : h % 12, m);
}
// temperature in degrees Celsius; the degree sign is drawn as a small ring so it never depends on font glyphs
void tempLabel(int f, float t, int cx, int base, uint16_t col, bool pill = true) {
  char n[8]; snprintf(n, sizeof(n), "%d", (int)lroundf(t));
  int w = textW(f, n) + 5 + textW(f, "C"), x0 = cx - w / 2;
  if (pill) gfx->fillRoundRect(cx - w / 2 - 10, base - fontCap(f) - 6, w + 20, fontCap(f) + 12, (fontCap(f) + 12) / 2, mix(K_MID, envCur.grass, 22));
  drawText(f, n, x0, base, col);
  int rx = x0 + textW(f, n) + 1, ry = base - fontCap(f); gfx->fillRect(rx + 1, ry, 2, 1, col); gfx->fillRect(rx, ry + 1, 1, 2, col); gfx->fillRect(rx + 3, ry + 1, 1, 2, col); gfx->fillRect(rx + 1, ry + 3, 2, 1, col);
  drawText(f, "C", rx + 5, base, col);
}
void drawTimeBlock(int base, uint16_t ink, uint16_t sub) {
  char b[16]; if (timeOk) fmtTime(b, hh, mm); else snprintf(b, sizeof(b), "--:--");
  ctext(FN_CLOCK, b, 120, base, ink);
  if (!cfg.h24 && timeOk) ctext(FN_SM, hh >= 12 ? "PM" : "AM", 120, base + 16, sub);
}
const char *QUOTES[] = {"Small steps still move you forward.", "You've got this. One thing at a time.", "Breathe in. You are doing great.",
  "Progress, not perfection.", "Be kind to your future self.", "Rest is part of the work.", "Start where you are.",
  "Tiny habits make big changes.", "Today is a good day to begin.", "Your best is enough for today.", "Focus on the next small thing.",
  "Take it slow and keep going.", "You're doing better than you think.", "Drink water. Stretch. Smile.", "Good things take a little time.",
  "Every expert was once a beginner.", "Make today a little bit better.", "Be proud of how far you've come."};
const int NQ = sizeof(QUOTES) / sizeof(QUOTES[0]);
void quoteTick(uint32_t now) {            // one quote for ~9 s, then about 35 s of calm
  if (!cfg.quotes || mode != MD_HOME || scr != SC_HOME || activeR >= 0) { quoteUntil = 0; return; }
  if (quoteUntil && due(now, quoteUntil)) { quoteUntil = 0; nextQuote = now + 35000; }
  if (!quoteUntil && due(now, nextQuote)) { quoteIdx = quoteIdx < 0 ? (int)(now % NQ) : (quoteIdx + 1) % NQ; quoteUntil = now + 9000; }
}
void drawTempLabel(int base, uint16_t ink) {
  if (quoteUntil && quoteIdx >= 0) {      // quote replaces the temperature for a moment, on a soft pill for contrast
    gfx->fillRoundRect(48, 178, 144, 40, 14, mix(K_MID, envCur.grass, 22));
    wrapText(FN_SM, QUOTES[quoteIdx], 124, 120, 194, 15, K_CREAM); return;
  }
  if (wxFresh()) tempLabel(FN_BTN, wxT, 120, base, K_CREAM);
  else {
    const char *m = wxHave ? "Weather not updated" : "Weather unavailable"; int w = textW(FN_SM, m) + 20;
    gfx->fillRoundRect(120 - w / 2, base - 18, w, 26, 13, mix(K_MID, envCur.grass, 22)); ctext(FN_SM, m, 120, base - 1, K_CREAM);
  }
}
// small meaningful status: only shown when something needs attention
void drawStatusDot(bool linked) {
  if (!everLinked || linked) return;
  gfx->fillCircle(120, 14, 3, K_YEL);
}
bool linkedNow(uint32_t now) { return everLinked && (now - lastRx) < 20000; }

// ---------- HOME ----------
void drawHome(uint32_t now) {
  int gy = 176;
  drawEnvironment(now, gy, true);
  petTick(now);
  Pose p = basePose(30, 42);
  petScale(4);
  if (hopUntil && !due(now, hopUntil)) p.g = 42 - 1, p.foot = 1;
  if (envCls == 5) p.scarf = true;
  if (envCls == 4) p.armR = 2;
  drawPet(p);
  if (envCls == 4) {                     // umbrella held in the raised arm
    int ux = p.x * 4 + 40, uy = 42 * 4 - 76;
    gfx->fillRect(ux, uy + 4, 1, 40, K_MID);
    for (int i = 0; i < 6; i++) gfx->fillRect(ux - 24 + i * 3, uy + 4 - (i < 4 ? i * 2 : 5 - (i - 3)), 48 - i * 6, 2, i % 2 ? K_PEACH : COL(214, 150, 126));
    gfx->fillRect(ux - 24, uy + 4, 48, 3, K_PEACH);
  }
  drawRing(now, mix(envCur.sky.b, K_MID, 30), envDark() ? K_SAGE : COL(255, 255, 255));
  drawTimeBlock(78, inkOnSky(), inkOnSky());
  quoteTick(now);
  drawTempLabel(200, K_CREAM);
  regBtn(B_MORE, 90, 208, 60, 28); if (!quoteUntil) chevron(120, 221, 2, pressedNow(B_MORE) ? K_CREAM : mix(K_CREAM, envCur.grass, 45));
  drawStatusDot(linkedNow(now));
}

// ---------- MUSIC (an interactive desk companion, not a player) ----------
uint8_t musicNow(uint32_t now) { return (mAt && now - mAt < 15000UL) ? musicState : 0; }   // stale = laptop silent = no session
void iconMedia(int kind, int cx, int cy, uint16_t c) {       // 0 prev, 1 play, 2 pause, 3 next
  if (kind == 1) gfx->fillTriangle(cx - 5, cy - 8, cx - 5, cy + 8, cx + 8, cy, c);
  else if (kind == 2) { gfx->fillRect(cx - 6, cy - 7, 4, 14, c); gfx->fillRect(cx + 3, cy - 7, 4, 14, c); }
  else if (kind == 0) { gfx->fillRect(cx - 8, cy - 7, 3, 14, c); gfx->fillTriangle(cx + 7, cy - 7, cx + 7, cy + 7, cx - 4, cy, c); }
  else { gfx->fillRect(cx + 6, cy - 7, 3, 14, c); gfx->fillTriangle(cx - 7, cy - 7, cx - 7, cy + 7, cx + 4, cy, c); }
}
void mediaButton(uint8_t id, int cx, int cy, int sz, int kind) {
  int x = cx - sz / 2, y = cy - sz / 2; regBtn(id, x, y, sz, sz); bool pr = pressedNow(id);
  gfx->fillCircle(cx, cy, sz / 2 - (pr ? 2 : 0), pr ? K_PANEL2 : mix(K_MID, envCur.grass, 12)); iconMedia(kind, cx, cy, K_CREAM);
}
void trimTo(char *dst, const char *src, int f, int maxW) {
  snprintf(dst, 40, "%s", src);
  if (textW(f, dst) <= maxW) return;
  int n = strlen(dst); while (n > 1 && textW(f, dst) + textW(f, "...") > maxW) dst[--n] = 0;
  strcat(dst, "...");
}
void drawMusic(uint32_t now) {
  int gy = 176; skyBodies = false; drawEnvironment(now, gy, true); skyBodies = true; petTick(now);
  uint8_t ms = musicNow(now);
  Pose p = basePose(30, 42); p.phones = ms != 0; petScale(4);
  int beat = (now / 450) % 2, sway = 0;
  if (ms == 2 && !cfg.reduce) {                                // playing: sways, nods on the beat, sings, eyes squeeze happily
    sway = beat ? 3 : -3; p.face = ((now / 7000) % 4 == 3) ? 5 : (((now / 1800) % 3 == 2) ? 0 : 1); p.ey = beat ? 1 : 0; p.breath = beat;
    p.foot = beat;
  } else if (ms == 1) { p.face = 0; p.ey = 0; }                // paused: calm, headphones on, waiting
  else { p.face = 4; p.phones = false; }                       // nothing playing: sleepy and patient
  OXs = sway; drawPet(p); OXs = 0;
  if (ms == 2 && !cfg.reduce) for (int i = 0; i < 2; i++) {    // two floating notes, rising and fading, offset in time
    int t = (int)((now / 30 + i * 50) % 100), nx = (i ? 168 : 62) + (i ? 6 : -6) * t / 100, ny = 118 - t * 56 / 100;
    gfx->fillRect(nx, ny, 5, 4, mix(K_PEACH, envCur.sky.b, t)); gfx->fillRect(nx + 4, ny - 9, 1, 10, mix(K_PEACH, envCur.sky.b, t)); gfx->fillRect(nx + 4, ny - 9, 4, 2, mix(K_PEACH, envCur.sky.b, t));
  }
  uint16_t ink = inkOnSky(); char b[44];
  if (ms == 0) { ctext(FN_BTN, musicErr ? "Music not set up" : "No music playing", 120, 58, ink); ctext(FN_SM, musicErr ? "Laptop needs: pip install winsdk" : (mAt && now - mAt < 15000UL ? "Play something on your laptop" : "Waiting for your laptop"), 120, 75, ink); }
  else { trimTo(b, mTitle[0] ? mTitle : "Now playing", FN_BTN, 150); ctext(FN_BTN, b, 120, 58, ink); if (mArtist[0]) { trimTo(b, mArtist, FN_SM, 140); ctext(FN_SM, b, 120, 75, ink); } else ctext(FN_SM, ms == 1 ? "Paused" : "Playing", 120, 75, ink); }
  iconButton(B_HOME, 120, 24, 36, 1, mix(K_MID, envCur.sky.a, 40));
  mediaButton(B_MPREV, 76, 205, 36, 0); mediaButton(B_MPLAY, 120, 205, 44, ms == 2 ? 2 : 1); mediaButton(B_MNEXT, 164, 205, 36, 3);
  drawToast(now, 96);
}

// ---------- CHILL ----------
void drawChill(uint32_t now) {
  gfx->fillScreen(COL(52, 44, 58));
  int y0 = 150;
  for (int y = 0; y < y0; y++) { int hw = halfW(y); if (hw > 0) gfx->drawFastHLine(120 - hw, y, hw * 2, mix(COL(58, 48, 72), COL(86, 66, 82), y * 100 / y0)); }
  gfx->fillRect(0, y0, 240, 90, COL(94, 70, 66)); gfx->fillRect(0, y0, 240, 2, COL(118, 88, 80));
  // window with live weather
  int wx = 160, wy = 52, ww = 36, wh = 30;
  gfx->fillRect(wx - 2, wy - 2, ww + 4, wh + 4, COL(214, 190, 160));
  EnvPal pal = envCur; uint16_t sk = isNight() ? pal.sky.b : pal.sky.a;
  gfx->fillRect(wx, wy, ww, wh, sk);
  if (isNight() && envClass() != 4) gfx->fillCircle(wx + 24, wy + 9, 4, COL(236, 226, 196));
  else if (!isNight() && envClass() <= 1) gfx->fillCircle(wx + 24, wy + 9, 5, K_YEL);
  else if (envClass() == 4) for (int i = 0; i < 4; i++) gfx->fillRect(wx + 5 + i * 8, wy + 4 + ((now / 120 + i * 3) % 18), 1, 3, COL(190, 210, 232));
  else if (envClass() == 5) for (int i = 0; i < 4; i++) gfx->fillRect(wx + 5 + i * 8, wy + 3 + ((now / 300 + i * 5) % 20), 2, 2, C_WHITE);
  else if (envClass() >= 2 && envClass() != 6) gfx->fillRect(wx + 6, wy + 8, 20, 5, pal.cloud);
  gfx->fillRect(wx + ww / 2 - 1, wy, 2, wh, COL(214, 190, 160)); gfx->fillRect(wx, wy + wh / 2 - 1, ww, 2, COL(214, 190, 160));
  // TV (left), couch (center-bottom)
  int tvx = 22, tvy = 100; gfx->fillRect(tvx, tvy, 46, 30, COL(30, 28, 40)); gfx->fillRect(tvx + 3, tvy + 3, 40, 22, mix(COL(60, 80, 112), K_SKY, (int)(30 + 20 * sinf(now / 1800.0f))));
  gfx->fillRect(tvx + 18, tvy + 30, 10, 3, COL(30, 28, 40));
  petTick(now);
  // couch
  gfx->fillRoundRect(62, 128, 118, 40, 10, COL(176, 110, 106)); gfx->fillRoundRect(54, 140, 20, 34, 8, COL(150, 90, 90)); gfx->fillRoundRect(170, 140, 20, 34, 8, COL(150, 90, 90));
  gfx->fillRect(72, 156, 98, 14, COL(196, 128, 120));
  Pose p = basePose(30, 39); p.mode = 1; petScale(4); p.armL = 0; p.armR = 0; p.face = ((now / 5000) % 5 == 4) ? 4 : 1;
  p.x = 30; p.g = 39; drawPet(p);
  gfx->fillRect(78, 160, 84, 12, COL(196, 128, 120));
  // snack
  gfx->fillRect(138, 150, 12, 4, COL(240, 220, 190)); gfx->fillRect(140, 146, 8, 4, K_PEACH);
  drawRing(now, COL(88, 70, 92), K_PEACH);
  drawTimeBlock(36, K_CREAM, K_TEXT2);
  if (wxFresh()) tempLabel(FN_SM, wxT, 120, 192, K_CREAM, false); else ctext(FN_SM, "Chill mode", 120, 192, K_CREAM);
  iconButton(B_HOME, 96, 218, 36, 1, COL(70, 56, 76));
  iconButton(B_SETTINGS, 144, 218, 36, 0, COL(70, 56, 76));
}

// ---------- WORK ----------
void drawDeskScene(uint32_t now, int baseY) {
  // monitor (left), lamp (right), mug (interactive)
  gfx->fillRect(36, baseY - 34, 40, 28, COL(36, 44, 54)); gfx->fillRect(39, baseY - 31, 34, 22, COL(70, 104, 128));
  for (int i = 0; i < 3; i++) gfx->fillRect(43, baseY - 27 + i * 6, 10 + ((now / 1100 + i * 2) % 3) * 6, 2, K_CREAM);
  gfx->fillRect(52, baseY - 6, 8, 6, COL(36, 44, 54));
  gfx->fillRect(184, baseY - 26, 2, 26, K_TEXT2); gfx->fillRect(176, baseY - 32, 14, 6, K_YEL);
}
void drawDeskFront(uint32_t now, int baseY) {
  gfx->fillRect(36, baseY, 168, 6, COL(168, 122, 92)); gfx->fillRect(44, baseY + 6, 5, 16, COL(140, 98, 74)); gfx->fillRect(191, baseY + 6, 5, 16, COL(140, 98, 74));
  int mx = 164, my = baseY - 13; regBtn(B_COFFEE, mx - 10, my - 12, 36, 34);
  uint16_t mc = pressedNow(B_COFFEE) ? mix(K_CREAM, C_WHITE, 60) : K_CREAM;
  gfx->fillRect(mx, my, 14, 13, mc); gfx->fillRect(mx + 14, my + 3, 4, 6, mc); gfx->fillRect(mx + 15, my + 5, 2, 2, COL(168, 122, 92));
  gfx->fillRect(mx + 1, my + 1, 12, 3, COL(110, 74, 52));
  if (!cfg.reduce && (now / 1500) % 3 == 0) gfx->fillRect(mx + 5, my - 5 - (int)((now / 350) % 3), 1, 3, COL(210, 200, 190));
}
void camIconFor(uint32_t now, int cx, int cy) {
  int st = 4;
  if (!strcmp(camState, "nocam") || !strcmp(camState, "denied") || !strcmp(camState, "error")) st = 3;
  else if (calPct >= 0 && !calDone) st = 2;
  else if (wPaused || (camWanted && !strcmp(camState, "off"))) st = camWanted ? 1 : 3;
  else if (!strcmp(camState, "on")) st = 0;
  if (!camWanted) st = 3;
  regBtn(B_CAMICON, cx - 18, cy - 17, 36, 34);
  iconCam(cx, cy, K_CREAM, K_MID, st);
}
void fmtElapsed(char *b, uint32_t ms) { uint32_t s = ms / 1000; snprintf(b, 16, "%lu:%02lu", (unsigned long)(s / 3600), (unsigned long)((s / 60) % 60)); }
uint32_t workElapsed(uint32_t now) { return (wPaused ? wPausedAt : now) - wStart - wPausedTotal; }
void drawWork(uint32_t now) {
  gfx->fillScreen(COL(30, 44, 52));
  for (int y = 0; y < 140; y++) { int hw = halfW(y); if (hw > 0) gfx->drawFastHLine(120 - hw, y, hw * 2, mix(COL(34, 52, 62), COL(46, 66, 76), y * 100 / 140)); }
  gfx->fillRect(0, 140, 240, 100, COL(46, 56, 60));
  petTick(now); int base = 138; drawDeskScene(now, base);
  Pose p = basePose(30, 34); p.mode = 1; petScale(4); p.face = (wPaused || !camShouldRun()) ? 0 : 0;
  bool typing = !wPaused; p.armL = 1; p.armR = 1; if (typing && !cfg.reduce && (now / 350) % 2) p.armL = 0; else if (typing && !cfg.reduce) p.armR = 0;
  if (!cfg.reduce && (now / 7000) % 5 == 4) p.face = 4;
  p.x = 30; p.g = 34; drawPet(p);
  gfx->fillRect(100, base - 11, 40, 10, COL(168, 176, 188)); gfx->fillRect(102, base - 9, 36, 6, COL(120, 130, 144)); gfx->fillRect(119, base - 8, 3, 3, K_CREAM);
  drawDeskFront(now, base);
  progressRing(0, COL(52, 68, 78), COL(52, 68, 78), 113, 3);
  { float f = (ss + epochFrac()) / 60.0f; progressRing(f, COL(52, 68, 78), K_SKY, 113, 3); }
  char b[16]; fmtTime(b, hh, mm); ctext(FN_HEAD, timeOk ? b : "--:--", 120, 34, K_CREAM);
  char e[16]; fmtElapsed(e, workElapsed(now)); ctext(FN_CLOCK, e, 120, 184, wPaused ? K_YEL : K_CREAM);
  camIconFor(now, 74, 204);
  button(B_PAUSE, 92, 194, 56, 30, wPaused ? "Resume" : "Pause", 1, FN_SM);
  iconButton(B_HOME, 166, 204, 34, 1);
}
uint32_t intervalMs(int t) {
  switch (t) { case R_WATER: return cfg.water * 60000UL; case R_STRETCH: return cfg.stretch * 60000UL; case R_MOVE: return cfg.move * 60000UL;
    case R_EYES: return cfg.eyes * 60000UL; case R_SIT: return 90UL * 60000UL; default: return 10UL * 60000UL; }
}
bool timedType(int t) { return t == R_WATER || t == R_STRETCH || t == R_MOVE || t == R_EYES || t == R_SIT; }
void rescheduleType(int t, uint32_t now) { rem[t].pend = false; rem[t].snoozeUntil = 0; rem[t].dueAt = now + intervalMs(t); }
void scheduleAll(uint32_t now) {            // boot only: every reminder keeps its own clock afterwards (mode/screen changes never reset it)
  for (int t = 0; t < R_N; t++) { rem[t].pend = false; rem[t].snoozeUntil = 0; rem[t].dueAt = now + intervalMs(t); }
  sitSince = now; activeR = -1; eyeEnd = 0; gapUntil = now + 5000;
}
bool typeAllowed(int t) {
  if (dnd) return false;
  if (t == R_WATER) return true;                // hydration reaches you in every mode, even while work is paused
  switch (mode) {
    case MD_HOME: case MD_MUSIC: case MD_CHILL: return t == R_WATER || t == R_STRETCH || t == R_MOVE || t == R_EYES || t == R_SIT;
    case MD_WORK:
      if (wPaused) return false;
      if (t == R_POSTURE) return camShouldRun() && calDone;
      if (t == R_PHONE) return cfg.phone && camShouldRun();
      return true;
    case MD_LOCK:
      if (lPhase == LP_BREAK || lPhase == LP_BDONE) return t == R_WATER || t == R_MOVE || t == R_STRETCH || t == R_EYES;
      return false;
  }
  return false;
}
bool overlayOk(int t) {
  if (scr == SC_PERM || scr == SC_CALIB) return false;                 // never interrupt camera setup
  if (mode == MD_LOCK && (lPhase == LP_FOCUS || lPhase == LP_FLOW)) return false;   // focus time gets the small banner instead
  if (t == R_WATER) return true;                                      // water comes through on every screen, settings included
  if (scr == SC_SETCAT || scr == SC_SETLIST || scr == SC_LMENU || scr == SC_LCUSTOM) return false;
  return true;
}
void sayLevel(int t, int lvl) {                 // friendly -> firm -> cross, always in the same Ana voice (the laptop only raises the pace a little when cross)
  if (dnd || !cfg.sound) return;
  if (lvl >= 2) txf("EVT:sayx:angry|%s", R_ANGRY_SAY[t]);
  else if (lvl == 1) txf("EVT:say:Hey, a gentle reminder. %s", R_SAY[t]);
  else txf("EVT:say:%s", R_SAY[t]);
}
uint8_t takeLevel(int t) { uint8_t l = nag[t] > 2 ? 2 : nag[t]; if (nag[t] < 250) nag[t]++; return l; }
void showReminder(int t, uint32_t now) {
  activeR = t; activeShown = 1; activeDeadline = now + 45000; eyeEnd = 0;
  activeLvl = takeLevel(t); sayLevel(t, activeLvl);
}
void clearActive(uint32_t now, uint32_t gap) { activeR = -1; eyeEnd = 0; gapUntil = now + gap; }
uint32_t gapMs() { return 6000UL; }                       // queued reminders follow one another, never on top of each other
uint32_t snoozeMs(int t) { uint32_t m = intervalMs(t) / 2; if (m < 60000UL) m = 60000UL; if (m > 300000UL) m = 300000UL; return m; }
void ackReminder(uint32_t now) {
  int t = activeR; if (t < 0) return;
  txf("EVT:ack:%s\n", R_KEY[t]);
  rem[t].pend = false; rem[t].snoozeUntil = 0; rem[t].dueAt = now + intervalMs(t); nag[t] = 0;       // Done: back to friendly
  if (t == R_POSTURE || t == R_PHONE) postureCool = now + 10UL * 60000UL;
  if (t == R_WATER) drinkUntil = now + 3500;
  setMood(5, 2400); toastSet("Thanks!", 2200);
  clearActive(now, gapMs());
}
void snoozeReminder(uint32_t now) {
  int t = activeR; if (t < 0) return;
  rem[t].snoozeUntil = now + snoozeMs(t); if (!timedType(t)) rem[t].pend = true;
  txf("EVT:snooze:%s\n", R_KEY[t]);
  toastSet("Later, then", 1500); clearActive(now, 8000);
}
void skipReminder(uint32_t now) {
  int t = activeR; if (t < 0) return;
  rem[t].pend = false; rem[t].snoozeUntil = 0; rem[t].dueAt = now + intervalMs(t);
  if (t == R_POSTURE || t == R_PHONE) postureCool = now + 10UL * 60000UL;
  txf("EVT:skip:%s\n", R_KEY[t]);
  clearActive(now, gapMs());
}
void missedReminder(uint32_t now) {
  int t = activeR; if (t < 0) return;
  rem[t].pend = false; rem[t].snoozeUntil = 0; rem[t].dueAt = now + imax(intervalMs(t) / 2, 60000UL);
  if (t == R_POSTURE || t == R_PHONE) postureCool = now + 10UL * 60000UL;
  txf("EVT:missed:%s\n", R_KEY[t]);
  missedUntil = now + 4000; clearActive(now, gapMs());
}
bool inFocus() { return mode == MD_LOCK && lActive && !lPaused && dlg == 0 && (lPhase == LP_FOCUS || lPhase == LP_FLOW); }
void bannerAct(int how, uint32_t now) {        // 0 done, 1 later
  if (bannerR < 0) return;
  int keep = activeR; activeR = bannerR; bannerR = -1;
  if (how == 0) ackReminder(now); else snoozeReminder(now);
  activeR = keep; gapUntil = now + 90000UL;      // after a nudge, stay quiet for a while
}
void remindTick(uint32_t now) {
  if (dnd) bannerR = -1;
  if (bannerR >= 0 && !inFocus()) bannerR = -1;
  if (inFocus() && activeR < 0) {                // during focus: a small banner, never a full-screen overlay, spoken too
    if (bannerR >= 0) { if (due(now, bannerUntil)) bannerAct(1, now); return; }
    if (dnd || !due(now, gapUntil)) return;
    for (int i = 0; i < R_N; i++) { int t = PRIO[i];
      if (t != R_WATER && t != R_STRETCH && t != R_MOVE && t != R_EYES) continue;
      if (!due(now, rem[t].snoozeUntil)) continue;
      if (rem[t].pend || due(now, rem[t].dueAt)) { bannerR = t; bannerUntil = now + 15000UL; bannerLvl = takeLevel(t); sayLevel(t, bannerLvl); return; } }
    return;
  }
  if (activeR >= 0) {
    if (!typeAllowed(activeR)) { activeR = -1; eyeEnd = 0; return; }       // mode changed / paused / DND
    if (eyeEnd) { if (due(now, eyeEnd)) { ackReminder(now); toastSet("Refreshed", 2500); sayText("You can open your eyes now."); } return; }
    if (due(now, activeDeadline)) {
      if (++activeShown > 3) missedReminder(now);
      else { activeDeadline = now + 45000; activeLvl = takeLevel(activeR); sayLevel(activeR, activeLvl); }
    }
    return;
  }
  if (!due(now, gapUntil)) return;
  for (int i = 0; i < R_N; i++) {
    int t = PRIO[i];
    if (!typeAllowed(t) || !overlayOk(t) || !due(now, rem[t].snoozeUntil)) continue;
    bool ready = rem[t].pend || (timedType(t) && due(now, rem[t].dueAt));
    if (ready) { showReminder(t, now); return; }
  }
}
void postureEvent(bool bad, uint32_t now) {
  postureBad = bad;
  if (mode != MD_WORK) return;
  if (bad) { if (due(now, postureCool) && !rem[R_POSTURE].pend && activeR != R_POSTURE) rem[R_POSTURE].pend = true; }
  else {
    rem[R_POSTURE].pend = false;
    if (activeR == R_POSTURE) { txLine("EVT:ack:posture"); nag[R_POSTURE] = 0; postureCool = now + 10UL * 60000UL; setMood(1, 2000); toastSet("Nice posture", 2200); clearActive(now, 20000); }
  }
}

// ---------- modes ----------
void camRequest() { sendCamReq(); }
void leaveMode(uint32_t now) {
  if (mode == MD_WORK) { camWanted = false; strcpy(camState, "off"); calPct = -1; calDone = false; userAway = false; postureBad = false; }
  if (mode == MD_LOCK) { lPaused = false; dlg = 0; lActive = false; lPhase = LP_FOCUS; }
  wPaused = false; activeR = -1; eyeEnd = 0;
  (void)now;
}
void enterMode(Mode m) {
  uint32_t now = millis();
  if (m == mode) return;
  leaveMode(now);
  bool wasWork = (mode == MD_WORK); dlg = 0;
  mode = m;
  switch (m) {
    case MD_WORK:
      wStart = now; wPaused = false; wPausedTotal = 0; coffeeCount = coffeeCount; calPct = -1; calDone = false; userAway = false;
      if (cfg.camPerm == 1) { camWanted = true; scr = SC_CALIB; calPct = 0; calEnter = 0; } else if (cfg.camPerm == 2) { camWanted = false; scr = SC_WORK; }
      else scr = SC_PERM;
      break;
    case MD_LOCK: scr = SC_LMENU; scrollY = 0; scrollV = 0; break;
    default: scr = SC_HOME; break;
  }
  txf("EVT:mode:%s\n", modeName());
  if (m == MD_MUSIC) { mAt = 0; txLine("EVT:media:status"); }
  if (wasWork || m == MD_WORK) sendCamReq();
}
void pauseWork(uint32_t now) {
  if (wPaused) {                                       // resume: shift every timer by the pause length
    uint32_t d = now - wPausedAt; wPausedTotal += d; wPaused = false;
    for (int t = 0; t < R_N; t++) { rem[t].dueAt += d; if (rem[t].snoozeUntil) rem[t].snoozeUntil += d; }
    gapUntil += d; sitSince += d;
  } else { wPaused = true; wPausedAt = now; activeR = -1; eyeEnd = 0; }
  sendCamReq();
}
uint32_t workElapsedSec(uint32_t now) {
  uint32_t end = wPaused ? wPausedAt : now; return (end - wStart - wPausedTotal) / 1000;
}
void logCoffee(uint32_t now) {
  coffeeCount++;
  txLine("EVT:coffee");
  if (timeOk && hh >= cfg.cutoff) { rem[R_COFFEE].pend = true; rem[R_COFFEE].snoozeUntil = 0; gapUntil = now; }
  else { char b[28]; snprintf(b, sizeof(b), "Coffee %d logged", coffeeCount); toastSet(b, 2500); }
}
void workTick(uint32_t now) {
  if (mode != MD_WORK) return;
  if (userAway) {                                      // leaving the desk counts as a break
    if (due(now, awayAt + 120000UL)) { for (int t = R_MOVE; t <= R_MOVE; t++) rem[t].dueAt = now + intervalMs(t); sitSince = now; rem[R_SIT].dueAt = now + intervalMs(R_SIT); awayAt = now + 3600000UL; }
  }
  if (timeOk && cutoffDay != (int)homeDay && hh >= cfg.cutoff && coffeeCount > 0 && !wPaused) {
    cutoffDay = (int)homeDay; rem[R_COFFEE].pend = true;
  }
}

// ---------- lock-in ----------
void lockBeginFocus(uint32_t now) {
  const Tech &T = TECH[techIdx]; lPhase = T.flow ? LP_FLOW : LP_FOCUS; lStart = now; lPaused = false; lActive = true;
  int wm = (techIdx == 6) ? customWork : T.work; lEnd = now + (uint32_t)wm * 60000UL;
  sayText("Focus session started. You can do this!");
  txf("EVT:focus_start:%s\n", T.name);
}
void lockBeginBreak(uint32_t now, int minutes) {
  lPhase = LP_BREAK; lStart = now; lEnd = now + (uint32_t)minutes * 60000UL; lPaused = false; gapUntil = now + 2000;
  sayText("Break time. Stretch and drink some water.");
}
int lockBreakMinutes() {
  const Tech &T = TECH[techIdx];
  if (T.flow) return constrain((int)(lWorkMs / 60000UL / 5), 5, 30);
  int wm = (techIdx == 6) ? customWork : T.work;
  int b = (techIdx == 6) ? imax(1, wm / 5) : T.brk;
  if (T.cycles > 1 && lRound % T.cycles == 0) b = T.longBrk;
  return b;
}
void lockStart(int idx) {
  techIdx = idx; lRound = 1; lWorkMs = 0; lTotalMs = 0; sessRounds = 0;
  if (idx == 6) { scr = SC_LCUSTOM; return; }
  scr = SC_LRUN; lockBeginFocus(millis()); activeR = -1;
}
void lockFocusDone(uint32_t now) {            // timer reached zero, or flowtime "break" pressed
  const Tech &T = TECH[techIdx];
  lWorkMs = TECH[techIdx].flow ? (now - lStart) : (uint32_t)((techIdx == 6) ? customWork : T.work) * 60000UL;
  lockSessions++; lockMinutes += (int)(lWorkMs / 60000UL); lTotalMs += lWorkMs; sessRounds++;
  if (lockSessions == 1) {
    if (streakDay == homeDay - 1) lockStreak++; else if (streakDay != homeDay) lockStreak = 1;
    streakDay = homeDay;
  }
  saveLock();
  lPhase = LP_CELEB; lCelebAt = now + 10000;
  sayText("Great work! Take a breather.");
  txLine("EVT:focus_done");
  rem[R_WATER].dueAt = now; rem[R_MOVE].dueAt = now;    // queued hydration + movement are released for the break
}
void lockPause(uint32_t now) {
  if (lPaused) {
    uint32_t d = now - lPausedAt; lPaused = false; lEnd += d; lStart += d;
    for (int t = 0; t < R_N; t++) { rem[t].dueAt += d; if (rem[t].snoozeUntil) rem[t].snoozeUntil += d; }
  } else { lPaused = true; lPausedAt = now; }
}
void lockTick(uint32_t now) {
  if (mode != MD_LOCK || lPaused || !lActive) return;
  if (lPhase == LP_FOCUS && due(now, lEnd)) lockFocusDone(now);
  else if (lPhase == LP_BREAK && due(now, lEnd)) { lPhase = LP_BDONE; sayText("Break over. Ready to focus again?"); activeR = -1; }
  else if (lPhase == LP_CELEB && due(now, lCelebAt)) lockBeginBreak(now, lockBreakMinutes());
}


// ---------- toast + reminder overlay ----------
void drawToast(uint32_t now, int y) {
  (void)now;
  if (!toast[0] || activeR >= 0 || due(millis(), toastUntil)) return;
  int w = textW(FN_BTN, toast) + 24; int x = 120 - w / 2;
  gfx->fillRoundRect(x, y - 16, w, 24, 12, K_PANEL); ctext(FN_BTN, toast, 120, y, K_CREAM);
}
bool angryDraw = false;
void miniPet(int cx, int g, int px, Pose &p) {
  if (angryDraw) { p.face = 3; p.blink = false; p.breath = false; if (!cfg.reduce) cx += ((millis() / 70) % 2) ? 2 : -2; }   // cross little pout, a tiny shake
  PXs = px; OXs = cx; OYs = g; p.x = 0; p.g = 0; drawPet(p); OXs = 0; OYs = 0; PXs = 4; }
void drawDroplet(int cx, int cy, int s, uint16_t c) {
  gfx->fillTriangle(cx, cy - s * 2, cx - s, cy, cx + s, cy, c); gfx->fillCircle(cx, cy + s / 3, s, c);
  gfx->fillRect(cx - s / 2, cy - s / 3, 2, imax(2, s / 2), mix(c, C_WHITE, 65));
}
// small round badge: one distinct icon per reminder. r = badge radius (0 = no badge)
void drawRIcon(int t, int cx, int cy, uint32_t now, int r) {
  if (r) gfx->fillCircle(cx, cy, r + 5, K_PANEL);
  int s = r >= 12 ? 1 : 0, ph = (now / 350) % 2;
  switch (t) {
    case R_WATER: drawDroplet(cx, cy - (s ? 3 : 1), s ? 6 : 3, K_SKY); break;
    case R_STRETCH: chevron(cx, cy + (ph ? -1 : 2) + (s ? 3 : 0), -2, K_SAGE); chevron(cx, cy - (s ? 6 : 3) + (ph ? 2 : 0), -2, K_SAGE); break;
    case R_MOVE: gfx->fillRoundRect(cx - 5, cy - 6 + (ph ? 0 : 3), 4, s ? 8 : 6, 2, K_PEACH); gfx->fillRoundRect(cx + 1, cy - 3 + (ph ? 3 : 0), 4, s ? 8 : 6, 2, K_PEACH); break;
    case R_EYES: gfx->fillRoundRect(cx - 8, cy - 3, 16, 7, 3, K_CREAM); gfx->fillCircle(cx, cy, 2, K_SKY); if (ph) gfx->fillRect(cx - 8, cy - 3, 16, 3, K_PANEL); break;
    case R_POSTURE: gfx->fillCircle(cx, cy - 5, 3, K_SAGE); gfx->fillRoundRect(cx - 3, cy - 1, 6, 9, 2, K_SAGE); break;
    case R_COFFEE: gfx->fillRect(cx - 5, cy - 3, 8, 8, K_CREAM); gfx->fillRect(cx + 3, cy - 1, 3, 4, K_CREAM); break;
    default: gfx->fillRoundRect(cx - 4, cy - 6, 8, 12, 3, K_CREAM); break;
  }
}
void drawOverlay(uint32_t now) {
  if (activeR < 0) return;
  bool focusBg = mode == MD_LOCK;
  uint16_t bg = focusBg && lPhase == LP_BREAK ? K_WARM : K_MID;
  if (activeR == R_WATER) bg = mix(bg, K_SKY, 10); else if (activeR == R_STRETCH) bg = mix(bg, K_SAGE, 8);
  else if (activeR == R_MOVE) bg = mix(bg, K_PEACH, 9); else if (activeR == R_EYES) bg = mix(bg, K_SKY, 3);
  if (activeLvl >= 2) bg = mix(bg, K_RED, 24);
  angryDraw = activeLvl >= 2 && !eyeEnd;
  gfx->fillScreen(bg); progressRing(0, K_PANEL, K_PANEL, 113, 3);
  petTick(now); Pose p = basePose(0, 0); p.breath = breathOn && !cfg.reduce; p.face = 0; int dx = 0, dy = 0, ph = (now / 600) % 4;
  bool still = cfg.reduce;
  switch (activeR) {
    case R_WATER: {                                           // sip, tilt, smile: the cup rises to the mouth and the water level drops
      p.armR = ph >= 2 ? 2 : 1; p.face = ph >= 2 ? 1 : 0;
      int cy = ph >= 2 ? 68 : 82, lvl = ph >= 2 ? 3 : 9; int cx = 120 + (ph >= 2 ? 38 : 42);
      miniPet(120, 92, 4, p);
      gfx->fillRect(cx, cy, 12, 14, K_CREAM); gfx->fillRect(cx + 1, cy + 1, 10, 12, bg); gfx->fillRect(cx + 1, cy + 14 - lvl - 1, 10, lvl, K_SKY);
      if (!still) for (int i = 0; i < 2; i++) { int y = 30 + (int)((now / 40 + i * 37) % 52); drawDroplet(72 + i * 96, y, 3, mix(K_SKY, bg, (y - 30) * 100 / 70)); }
      break; }
    case R_STRETCH: {                                         // both arms up, rising on tiptoe, sparkles either side
      p.armL = 2; p.armR = 2; p.face = ph % 2 ? 1 : 0; dy = (!still && (now / 500) % 2) ? 3 : 0; p.foot = (now / 500) % 2;
      miniPet(120, 92 - dy, 4, p);
      for (int i = 0; i < 2; i++) { int sx = i ? 178 : 62, sy = 58 + (!still ? (int)((now / 120 + i * 4) % 14) : 0); gfx->fillRect(sx, sy, 3, 3, K_YEL); gfx->fillRect(sx - 3, sy + 1, 9, 1, K_YEL); gfx->fillRect(sx + 1, sy - 3, 1, 9, K_YEL); }
      break; }
    case R_MOVE: {                                            // marching on the spot, side to side, with speed lines
      int st = (now / 300) % 2; dx = still ? 0 : (st ? 5 : -5); p.foot = st ? 1 : 2; p.armL = st ? 1 : 0; p.armR = st ? 0 : 1; p.face = 1;
      miniPet(120 + dx, 92 - (st ? 2 : 0), 4, p);
      if (!still) for (int i = 0; i < 3; i++) { int ly = 58 + i * 10; int lx = 40 + ((now / 60 + i * 9) % 22); gfx->fillRect(lx, ly, 14, 2, K_PANEL2); gfx->fillRect(240 - lx - 14, ly + 4, 14, 2, K_PANEL2); }
      break; }
    case R_EYES: {                                            // eyes slowly close and stay closed; a small moon and a breathing pet
      bool shut = eyeEnd ? true : ((now / 1400) % 2);
      p.blink = shut; p.face = shut ? 4 : 0; p.breath = !still && ((now / 1800) % 2);
      miniPet(120, 92, 4, p);
      gfx->fillCircle(178, 52, 8, COL(236, 226, 196)); gfx->fillCircle(182, 49, 7, bg);
      if (!still) { int zy = 60 - (int)((now / 90) % 24); gfx->fillRect(160, zy, 6, 1, K_TEXT2); gfx->fillRect(160, zy + 5, 6, 1, K_TEXT2); gfx->drawLine(165, zy, 160, zy + 5, K_TEXT2); }
      break; }
    case R_POSTURE: p.face = 0; p.breath = false; miniPet(120, 92, 4, p); gfx->fillRect(52, 40, 2, 52, K_SAGE); chevron(53, 38, -2, K_SAGE); break;
    default: p.face = 1; miniPet(120, 92, 4, p);
  }
  if (angryDraw && !still) for (int i = 0; i < 2; i++) { int k = (int)((now / 80 + i * 6) % 14); int sx = i ? 156 : 84; gfx->fillCircle(sx + (i ? k / 3 : -k / 3), 62 - k, 2 + k / 5, mix(bg, C_WHITE, 85 - k * 4)); }
  angryDraw = false;
  drawRIcon(activeR, 50, 54, now, 12);
  if (eyeEnd) {
    long sec = ((long)(int32_t)(eyeEnd - now) + 999) / 1000; if (sec < 0) sec = 0; if (sec > 99) sec = 99; char b[12]; snprintf(b, sizeof(b), "%ld", sec);
    ctext(FN_HEAD, "Eyes closed...", 120, 122, K_CREAM); ctext(FN_BIG, b, 120, 170, K_SKY); ctext(FN_SM, "seconds", 120, 190, K_TEXT2);
    return;
  }
  ctext(FN_HEAD, activeLvl >= 2 ? R_ANGRY_T[activeR] : R_TITLE[activeR], 120, 122, activeLvl >= 2 ? COL(240, 176, 168) : K_CREAM);
  ctext(FN_SM, activeLvl >= 2 ? R_ANGRY_H : (activeLvl == 1 ? "Psst, still waiting for you." : R_HINT[activeR]), 120, 142, K_TEXT2);
  button(B_SNOOZE, 30, 156, 60, 38, "Later", 1);
  button(B_DONE, 96, 156, 82, 38, activeR == R_EYES ? "Start" : "Done", 0);
  button(B_SKIP, 184, 156, 36, 38, "Skip", 2, FN_SM);
  if (mode == MD_LOCK && lActive && lPhase == LP_BREAK) { char t[12]; uint32_t rem_ = (lPaused ? lPausedAt : now); long s = (long)(int32_t)(lEnd - rem_) / 1000; if (s < 0) s = 0; snprintf(t, sizeof(t), "%ld:%02ld", s / 60, s % 60); ctext(FN_SM, t, 120, 208, K_TEXT2); }
}

// ---------- MODES ----------
void tileArt(int i, int cx, int cy, bool act) {
  Pose p = basePose(0, 0); p.face = 1; p.breath = false; p.blink = false;
  int g = cy + 12;
  if (i == 0) { miniPet(cx - 8, g, 2, p); gfx->fillRect(cx + 8, g - 14, 16, 11, COL(70, 104, 128)); gfx->fillRect(cx + 8, g - 14, 16, 1, K_CREAM); gfx->fillRect(cx + 5, g - 3, 22, 3, K_TEXT2); }
  else if (i == 1) { p.phones = true; miniPet(cx, g, 2, p); }
  else if (i == 2) { p.mode = 1; miniPet(cx, g - 2, 2, p); gfx->fillRoundRect(cx - 24, g - 8, 48, 12, 5, COL(176, 110, 106)); gfx->fillRoundRect(cx - 28, g - 12, 8, 16, 4, COL(150, 90, 90)); gfx->fillRoundRect(cx + 20, g - 12, 8, 16, 4, COL(150, 90, 90)); }
  else { p.glasses = false; miniPet(cx - 8, g, 2, p); gfx->fillRect(cx + 8, g - 10, 16, 10, K_CREAM); gfx->fillRect(cx + 15, g - 10, 2, 10, K_SKY); }
}
void drawModes(uint32_t now) {
  gfx->fillScreen(K_MID); petTick(now);
  ctext(FN_HEAD, "Choose a mode", 120, 38, K_CREAM);
  static const char *nm[4] = {"Work", "Music", "Chill", "Lock-In"};
  static const Mode md[4] = {MD_WORK, MD_MUSIC, MD_CHILL, MD_LOCK};
  static const uint16_t tl[4] = {COL(44, 66, 80), COL(60, 52, 70), COL(66, 52, 56), COL(44, 70, 66)};
  for (int i = 0; i < 4; i++) {
    int x = 31 + (i % 2) * 90, y = 52 + (i / 2) * 68; bool act = (mode == md[i]); uint8_t id = B_MWORK + i;
    regBtn(id, x, y, 86, 62); bool pr = pressedNow(id);
    gfx->fillRoundRect(x + (pr ? 1 : 0), y + (pr ? 1 : 0), 86, 62, 14, pr ? mix(tl[i], C_WHITE, 20) : tl[i]);
    if (act) gfx->drawRoundRect(x, y, 86, 62, 14, K_SAGE);
    tileArt(i, x + 43, y + 28, act);
    ctext(FN_SM, nm[i], x + 43, y + 56, K_CREAM);
  }
  iconButton(B_SETTINGS, 86, 210, 36, 0); iconButton(B_HOME, 154, 210, 36, 1);
  drawToast(now, 190);
}

// ---------- WORLD CLOCK ----------
void drawWorld(uint32_t now) {
  gfx->fillScreen(K_MID);
  ctext(FN_HEAD, "World clock", 120, 34, K_CREAM);
  if (!timeOk) { ctext(FN_BTN, "Waiting for time", 120, 120, K_YEL); return; }
  for (int i = 0; i < NZ; i++) {
    int y = 48 + i * 34; bool home = i == 0;
    if (i) drawDivider(y - 4, 74);
    bool day = wcH[i] >= 6 && wcH[i] < 18; int ix = 56, iy = y + 14;
    if (day) iconSun(ix, iy, K_YEL); else iconMoon(ix, iy, COL(236, 226, 196), K_MID);
    drawText(FN_BTN, WC_NAME[i], 72, y + 16, home ? K_SAGE : K_CREAM);
    char b[12]; if (cfg.h24) snprintf(b, sizeof(b), "%02d:%02d", wcH[i], wcM[i]); else snprintf(b, sizeof(b), "%d:%02d%c", wcH[i] % 12 == 0 ? 12 : wcH[i] % 12, wcM[i], wcH[i] < 12 ? 'a' : 'p');
    rtext(FN_BTN, b, 184, y + 16, home ? K_SAGE : K_CREAM);
    if (wcD[i] != 0) { int tx = 188; ctext(FN_SM, wcD[i] > 0 ? "+1" : "-1", 200, y + 15, K_PEACH); (void)tx; }
  }
  (void)now;
}

// ---------- SETTINGS (categories -> lists) ----------
const char *CAT_NAME[5] = {"Display", "Wellness", "Focus", "Privacy", "Device"};
const int CAT_N[5] = {4, 7, 3, 3, 3};
// row kinds: 0 toggle, 1 stepper(label/val), 2 info, 3 action
bool isDemoPreset() { return cfg.water == 3 && cfg.stretch == 5 && cfg.move == 6 && cfg.eyes == 10; }
bool isRealPreset() { return cfg.water == 45 && cfg.stretch == 45 && cfg.move == 60 && cfg.eyes == 20; }
void settingRow(int cat, int i, SRow &r) {
  r.kind = 1; r.on = false; r.val[0] = 0;
  auto L = [&](const char *s) { snprintf(r.lab, sizeof(r.lab), "%s", s); };
  switch (cat * 10 + i) {
    case 0: L("Brightness"); snprintf(r.val, 16, "%d%%", cfg.bright); break;
    case 1: L("Daily quotes"); r.kind = 0; r.on = cfg.quotes; break;
    case 2: L("24-hour clock"); r.kind = 0; r.on = cfg.h24; break;
    case 3: L("Reduce motion"); r.kind = 0; r.on = cfg.reduce; break;
    case 10: L("Preset"); strcpy(r.val, isDemoPreset() ? "Demo" : (isRealPreset() ? "Everyday" : "Custom")); break;
    case 11: L("Water every"); snprintf(r.val, 16, "%d min", cfg.water); break;
    case 12: L("Stretch every"); snprintf(r.val, 16, "%d min", cfg.stretch); break;
    case 13: L("Move every"); snprintf(r.val, 16, "%d min", cfg.move); break;
    case 14: L("Eye break"); snprintf(r.val, 16, "%d min", cfg.eyes); break;
    case 15: L("Coffee cutoff"); snprintf(r.val, 16, "%02d:00", cfg.cutoff); break;
    case 16: L("Do not disturb"); r.kind = 0; r.on = dnd; break;
    case 20: L("Default"); snprintf(r.val, 16, "%.12s", TECH[cfg.defTech].name); break;
    case 21: L("Auto-start breaks"); r.kind = 0; r.on = cfg.autoBreak; break;
    case 22: L("Show daily progress"); r.kind = 0; r.on = cfg.streak; break;
    case 30: L("Camera"); strcpy(r.val, cfg.camPerm == 1 ? "Allowed" : (cfg.camPerm == 2 ? "Off" : "Ask")); break;
    case 31: L("Sound & voice"); r.kind = 0; r.on = cfg.sound; break;
    case 32: L("Phone reminders"); r.kind = 0; r.on = cfg.phone; break;
    case 40: L("Location"); r.kind = 2; snprintf(r.val, 16, "%.12s", locName); break;
    case 41: L("Recalibrate posture"); r.kind = 3; strcpy(r.val, mode == MD_WORK && camShouldRun() ? "Start" : "Work only"); break;
    default: L("Reset settings"); r.kind = 3; strcpy(r.val, resetArm && !due(millis(), resetArm) ? "Tap again" : "Reset"); break;
  }
}
void settingsAct(int cat, int i, int dir) {          // dir: +1 / -1 / 0 toggle
  auto cyc = [&](uint8_t cur, const uint8_t *a, int n) { int k = 0; for (int j = 0; j < n; j++) if (a[j] == cur) k = j; k = (k + (dir < 0 ? n - 1 : 1)) % n; return a[k]; };
  switch (cat * 10 + i) {
    case 0: cfg.bright = (uint8_t)constrain((int)cfg.bright + (dir < 0 ? -15 : 15), 10, 100); applyBrightness(); break;
    case 1: cfg.quotes = !cfg.quotes; break;
    case 2: cfg.h24 = !cfg.h24; break;
    case 3: cfg.reduce = !cfg.reduce; break;
    case 10: if (isDemoPreset()) { cfg.water = 45; cfg.stretch = 45; cfg.move = 60; cfg.eyes = 20; } else { cfg.water = 3; cfg.stretch = 5; cfg.move = 6; cfg.eyes = 10; }
      for (int k = 0; k < 4; k++) rescheduleType(k, millis()); break;
    case 11: cfg.water = cyc(cfg.water, OPT_WATER, 7); rescheduleType(R_WATER, millis()); break;
    case 12: cfg.stretch = cyc(cfg.stretch, OPT_STRETCH, 6); rescheduleType(R_STRETCH, millis()); break;
    case 13: cfg.move = cyc(cfg.move, OPT_MOVE, 6); rescheduleType(R_MOVE, millis()); break;
    case 14: cfg.eyes = cyc(cfg.eyes, OPT_EYES, 5); rescheduleType(R_EYES, millis()); break;
    case 15: cfg.cutoff = (uint8_t)(12 + ((cfg.cutoff - 12) + (dir < 0 ? 7 : 1)) % 8); break;
    case 16: dnd = !dnd; if (dnd) activeR = -1; break;
    case 20: cfg.defTech = (uint8_t)((cfg.defTech + (dir < 0 ? 6 : 1)) % 7); break;
    case 21: cfg.autoBreak = !cfg.autoBreak; break;
    case 22: cfg.streak = !cfg.streak; break;
    case 30: cfg.camPerm = (uint8_t)((cfg.camPerm + (dir < 0 ? 2 : 1)) % 3); if (cfg.camPerm != 1 && mode == MD_WORK) { camWanted = false; sendCamReq(); } break;
    case 31: cfg.sound = !cfg.sound; sendSettings(); break;
    case 32: cfg.phone = !cfg.phone; sendSettings(); break;
    case 41: if (mode == MD_WORK && camShouldRun()) { txLine("EVT:cam:recal"); calPct = 0; calDone = false; scr = SC_CALIB; } break;
    case 42: if (resetArm && !due(millis(), resetArm)) { defaultsCfg(); applyBrightness(); resetArm = 0; toastSet("Settings reset", 1800); } else resetArm = millis() + 4000; return;
    default: return;
  }
  saveCfg();
}
void drawSetCat(uint32_t now) {
  (void)now; gfx->fillScreen(K_MID);
  ctext(FN_HEAD, "Settings", 120, 34, K_CREAM);
  for (int i = 0; i < 5; i++) {
    int y = 44 + i * 30; uint8_t id = B_CAT + i; regBtn(id, 42, y, 156, 28);
    bool pr = pressedNow(id); gfx->fillRoundRect(42, y, 156, 28, 14, pr ? K_PANEL2 : K_PANEL);
    drawText(FN_BTN, CAT_NAME[i], 58, y + 19, K_CREAM); chevron(182, y + 14, 1, K_TEXT2);
  }
  button(B_BACK, 84, 194, 72, 34, "Back", 1);
}
void drawSetList(uint32_t now) {
  (void)now; gfx->fillScreen(K_MID);
  ctext(FN_HEAD, CAT_NAME[setCat], 120, 34, K_CREAM);
  int n = CAT_N[setCat], rh = 38, top = 46, vis = 4; scrollMax = imax(0, (n - vis) * rh);
  scrollY = constrain(scrollY, 0, (float)scrollMax);
  for (int i = 0; i < n; i++) {
    int y = top + i * rh - (int)scrollY; if (y < top - rh + 10 || y > 190) continue;
    SRow r; settingRow(setCat, i, r); uint8_t id = B_ROW + i;
    if (y >= top - 4 && y + rh <= 192) { regBtn(id, 28, y, 184, rh - 4);
      bool pr = pressedNow(id); if (pr) gfx->fillRoundRect(28, y, 184, rh - 4, 12, K_PANEL);
      drawText(FN_BTN, r.lab, 36, y + 21, K_CREAM);
      if (r.kind == 0) toggleSwitch(168, y + 7, r.on); else if (r.kind == 1) { rtext(FN_BTN, r.val, 192, y + 21, K_SAGE); chevron(203, y + 15, 1, K_TEXT2); if (192 - textW(FN_BTN, r.val) - 11 > 36 + textW(FN_BTN, r.lab) + 8) chevron(192 - textW(FN_BTN, r.val) - 11, y + 15, -1, K_TEXT2); }
      else rtext(FN_BTN, r.val, 204, y + 21, K_TEXT2);
      drawDivider(y + rh - 3, 80); }
  }
  if (scrollMax > 0) { int th = 4 * rh / (n) ; gfx->fillRoundRect(218, top + (int)(scrollY * (vis * rh - th) / scrollMax), 2, th, 1, K_PANEL2); }
  button(B_BACK, 84, 194, 72, 34, "Back", 1);
}

// ---------- CAMERA PERMISSION + CALIBRATION ----------
void drawPerm(uint32_t now) {
  gfx->fillScreen(K_MID); petTick(now);
  iconCam(120, 44, K_SKY, K_MID, 4);
  wrapText(FN_BTN, "DeskMate can use your camera to remind you to adjust your posture.", 150, 120, 66, 17, K_CREAM);
  wrapText(FN_SM, "Images stay on your laptop.", 150, 120, 126, 14, K_TEXT2);
  button(B_ALLOW, 36, 146, 168, 34, "Enable camera", 0);
  button(B_NOCAM, 36, 184, 168, 30, "Continue without camera", 1, FN_SM);
  iconButton(B_HOME, 120, 16, 30, 1);
}
void drawCalib(uint32_t now) {
  gfx->fillScreen(K_MID); petTick(now);
  Pose p = basePose(0, 0); p.face = 1; p.breath = false; miniPet(120, 90, 4, p);
  bool seen = (now - lastSeen) < 4000 && lastSeen;
  if (calPct < 0) calPct = 0;
  if (!calEnter) calEnter = now;
  bool silent = calPct == 0 && !calDone && (now - calEnter) > 10000UL && (!strcmp(camState, "off") || !seen);
  ctext(FN_HEAD, "Sit up tall", 120, 120, K_CREAM);
  ctext(FN_SM, silent ? (strcmp(camState, "on") ? "Laptop camera not ready" : "I can't see you yet") : (!seen && calPct < 5 ? "I can't see you yet" : "Look at the screen"), 120, 138, (silent || (!seen && calPct < 5)) ? K_YEL : K_TEXT2);
  progressRing(calPct / 100.0f, K_PANEL, K_SAGE, 113, 3);
  gfx->fillRoundRect(60, 148, 120, 8, 4, K_PANEL); if (calPct > 0) gfx->fillRoundRect(60, 148, imax(8, calPct * 120 / 100), 8, 4, K_SAGE);
  if (calDone) { ctext(FN_BTN, "All set!", 120, 178, K_SAGE); }
  button(B_CALSKIP, 56, 186, 128, 34, calDone ? "Continue" : (silent ? "Continue without" : "Skip"), calDone ? 0 : 1);
  iconButton(B_HOME, 50, 54, 34, 1);
}

// ---------- LOCK-IN ----------
void lockMini(uint32_t now, int cx, int g, int kind) {     // 0 reading, 1 stretching/drinking, 2 resting, 3 cheering
  petTick(now); Pose p = basePose(0, 0); p.breath = breathOn && !cfg.reduce;
  if (kind == 0) { p.face = 1; p.armL = 1; p.armR = 1; p.glasses = false; }
  else if (kind == 1) { p.face = 1; p.armL = ((now / 700) % 2) ? 2 : 0; p.armR = ((now / 700) % 2) ? 2 : 1; }
  else if (kind == 2) { p.face = 4; p.mode = 1; }
  else { p.face = 5; p.armL = 2; p.armR = 2; }
  miniPet(cx, g, 2, p);
  if (kind == 0) { gfx->fillRect(cx - 8, g - 6, 16, 7, K_CREAM); gfx->fillRect(cx - 1, g - 6, 2, 7, K_SKY); }
  if (kind == 1) { gfx->fillRect(cx + 16, g - 12, 6, 8, K_SKY); }
}
void drawLockMenu(uint32_t now) {
  gfx->fillScreen(K_MID);
  lockMini(now, 120, 40, 0);
  ctext(FN_HEAD, "Lock-In", 120, 62, K_CREAM);
  int top = 70, rh = 37, vis = 3; scrollMax = (7 - vis) * rh + 4; scrollY = constrain(scrollY, 0, (float)scrollMax);
  for (int i = 0; i < 7; i++) {
    int y = top + i * rh - (int)scrollY; if (y < top - 6 || y + rh > 188) continue;
    uint8_t id = B_LROW + i; regBtn(id, 32, y, 176, rh - 6); bool pr = pressedNow(id);
    gfx->fillRoundRect(32, y, 176, rh - 6, 12, pr ? K_PANEL2 : K_PANEL);
    drawText(FN_BTN, TECH[i].name, 44, y + 15, K_CREAM); drawText(FN_SM, TECH[i].sub, 44, y + 28, K_TEXT2);
    if (i == cfg.defTech) gfx->fillCircle(196, y + 13, 3, K_SAGE);
  }
  
  iconButton(B_HOME, 120, 214, 38, 1);
}
void drawLockDetail(uint32_t now) {
  gfx->fillScreen(K_MID); const Tech &T = TECH[selTech];
  lockMini(now, 120, 42, 0);
  ctext(FN_HEAD, T.name, 120, 66, K_CREAM); ctext(FN_SM, T.sub, 120, 84, K_SKY);
  ctext(FN_SM, T.about1, 120, 108, K_TEXT2); ctext(FN_SM, T.about2, 120, 124, K_TEXT2); ctext(FN_SM, T.about3, 120, 140, K_TEXT2);
  button(B_LSTART, 44, 152, 152, 34, "Start", 0);
  button(B_BACK, 84, 192, 72, 30, "Back", 1, FN_SM);
}
void drawLockCustom(uint32_t now) {
  (void)now; gfx->fillScreen(K_MID); ctext(FN_HEAD, "Custom", 120, 34, K_CREAM);
  char b[16];
  ctext(FN_SM, "Focus", 120, 58, K_TEXT2); snprintf(b, sizeof(b), "%d min", customWork); ctext(FN_CLOCK, b, 120, 88, K_CREAM);
  iconButton(B_LMINUS, 52, 78, 40, 0); iconButton(B_LPLUS, 188, 78, 40, 0);
  ctext(FN_BTN, "-", 52, 84, K_CREAM); ctext(FN_BTN, "+", 188, 84, K_CREAM);
  ctext(FN_SM, "Break", 120, 112, K_TEXT2); snprintf(b, sizeof(b), "%d min", customBreak); ctext(FN_CLOCK, b, 120, 142, K_CREAM);
  iconButton(B_BMINUS, 52, 132, 40, 0); iconButton(B_BPLUS, 188, 132, 40, 0);
  ctext(FN_BTN, "-", 52, 138, K_CREAM); ctext(FN_BTN, "+", 188, 138, K_CREAM);
  button(B_LSTART, 44, 156, 152, 32, "Start", 0); button(B_BACK, 84, 192, 72, 30, "Back", 1, FN_SM);
}
void fmtMS(char *b, long s) { if (s < 0) s = 0; if (s >= 3600) snprintf(b, 16, "%ld:%02ld:%02ld", s / 3600, (s / 60) % 60, s % 60); else snprintf(b, 16, "%02ld:%02ld", s / 60, s % 60); }
void lockEnd(uint32_t now) {            // ends the session, keeps what was achieved
  if ((lPhase == LP_FOCUS || lPhase == LP_FLOW) && lActive) {
    long el = (long)((lPaused ? lPausedAt : now) - lStart);
    if (el > 60000) { lTotalMs += el; lockMinutes += (int)(el / 60000); lockSessions++; saveLock(); }
  }
  lActive = false; lPaused = false; lPhase = LP_SUMMARY; dlg = 0; activeR = -1;
}
void drawLockExitDlg() {
  gfx->fillScreen(K_MID); ctext(FN_HEAD, "Leave this session?", 120, 50, K_CREAM);
  ctext(FN_SM, "Your progress is saved.", 120, 70, K_TEXT2);
  button(B_DKEEP, 40, 84, 160, 34, "Keep going", 0);
  button(B_DEND, 40, 124, 160, 34, "End session", 1);
  button(B_DEXIT, 40, 164, 160, 30, "Back to Home", 2, FN_SM);
}
void drawLockRun(uint32_t now) {
  if (dlg) { drawLockExitDlg(); return; }
  bool brk = (lPhase == LP_BREAK || lPhase == LP_BDONE);
  uint16_t bg = brk ? K_WARM : K_MID, acc = brk ? K_PEACH : K_SKY;
  gfx->fillScreen(bg); char b[16];
  if (lPhase == LP_SUMMARY) {
    lockMini(now, 120, 52, 3);
    ctext(FN_HEAD, "Session complete", 120, 74, K_CREAM);
    fmtMS(b, (long)(lTotalMs / 1000)); ctext(FN_CLOCK, b, 120, 112, K_SAGE); ctext(FN_SM, "focused", 120, 128, K_TEXT2);
    char r[28]; snprintf(r, sizeof(r), "%d round%s", sessRounds, sessRounds == 1 ? "" : "s"); ctext(FN_BTN, r, 120, 148, K_CREAM);
    if (cfg.streak) { snprintf(r, sizeof(r), "Today: %d min", lockMinutes); ctext(FN_SM, r, 120, 164, K_TEXT2); }
    button(B_LAGAIN, 30, 176, 100, 34, "Another", 0); iconButton(B_HOME, 170, 193, 38, 1);
    return;
  }
  if (lPhase == LP_CELEB) {
    lockMini(now, 120, 56, 3); ctext(FN_HEAD, "Nice focus!", 120, 84, K_CREAM);
    fmtMS(b, (long)(lWorkMs / 1000)); ctext(FN_CLOCK, b, 120, 122, K_SAGE); ctext(FN_SM, "round complete", 120, 140, K_TEXT2);
    button(B_LBREAK, 52, 156, 136, 34, "Start break", 0); return;
  }
  const Tech &T = TECH[techIdx];
  progressRing(0, bg, bg, 113, 3);
  long total = (long)(lEnd - lStart), left = lPaused ? (long)(lEnd - lPausedAt) : (long)(lEnd - now);
  if (lPhase == LP_FLOW) { left = (long)((lPaused ? lPausedAt : now) - lStart); total = 3600000L; }
  float frac = total > 0 ? (lPhase == LP_FLOW ? (left % 3600000L) / 3600000.0f : 1.0f - (float)left / (float)total) : 0; if (frac < 0) frac = 0;
  if (lPhase == LP_BDONE) frac = 1;
  progressRing(frac, mix(bg, K_PANEL, 100), acc, 113, 3);
  lockMini(now, 120, 48, brk ? (lPhase == LP_BDONE ? 2 : 1) : 0);
  drawText(FN_SM, "", 0, 0, bg);
  ctext(FN_SM, brk ? "Break" : T.name, 120, 64, acc);
  if (lPhase == LP_BDONE) { ctext(FN_HEAD, "Break's over", 120, 118, K_CREAM); button(B_LNEXT, 44, 132, 152, 34, "Start next focus", 0); button(B_LEND, 74, 174, 92, 30, "Finish", 1, FN_SM); return; }
  fmtMS(b, (lPhase == LP_FLOW ? left : (left + 999)) / 1000); ctext(FN_BIG, b, 120, 112, K_CREAM);
  if (lPaused) ctext(FN_SM, "Paused", 120, 132, K_YEL);
  else { char r[24]; if (T.cycles > 1) snprintf(r, sizeof(r), "Round %d of %d", ((lRound - 1) % T.cycles) + 1, T.cycles); else snprintf(r, sizeof(r), "Round %d", lRound); ctext(FN_SM, r, 120, 132, K_TEXT2); }
  button(B_PAUSE, 36, 148, 80, 36, lPaused ? "Resume" : "Pause", 1); button(B_EXIT, 124, 148, 80, 36, "Exit", 1);
  if (bannerR >= 0 && inFocus()) {
    gfx->fillRoundRect(46, 188, 108, 28, 14, bannerLvl >= 2 ? mix(K_PANEL2, K_RED, 45) : K_PANEL2); regBtn(B_BDONE, 46, 188, 108, 28);
    drawRIcon(bannerR, 62, 202, now, 8); ctext(FN_SM, bannerLvl >= 2 ? R_ANGRY_T[bannerR] : R_TITLE[bannerR], 112, 206, K_CREAM);
    button(B_BLATER, 158, 188, 40, 28, "Later", 2, FN_SM);
  } else if (lPhase == LP_FLOW) button(B_LBREAK, 64, 190, 112, 28, "Take a break", 2, FN_SM);
  if (brk && activeR < 0 && cfg.autoBreak == false) { /* manual breaks: none */ }
}

// ---------- WORK DETAILS ----------
void drawWorkDetail(uint32_t now) {
  gfx->fillScreen(K_MID); ctext(FN_HEAD, "Work details", 120, 34, K_CREAM);
  const char *nm[4] = {"Water", "Stretch", "Move", "Eyes"}; int ty[4] = {R_WATER, R_STRETCH, R_MOVE, R_EYES};
  for (int i = 0; i < 4; i++) {
    int y = 50 + i * 26; long s = (long)(rem[ty[i]].dueAt - now) / 1000; if (s < 0) s = 0; char b[16]; snprintf(b, sizeof(b), "%ld min", (s + 59) / 60);
    drawText(FN_BTN, nm[i], 52, y + 16, K_CREAM); rtext(FN_BTN, b, 188, y + 16, K_TEXT2); if (i) drawDivider(y - 4, 70);
  }
  char c[24]; snprintf(c, sizeof(c), "Coffees today: %d", coffeeCount); ctext(FN_SM, c, 120, 166, K_TEXT2);
  button(B_RECAL, 40, 174, 80, 32, "Recalibrate", 1, FN_SM); button(B_BACK, 124, 174, 76, 32, "Back", 1, FN_SM);
}

// ---------- render ----------
void drawScene(uint32_t now) {
  if (mode == MD_MUSIC) drawMusic(now); else if (mode == MD_CHILL) drawChill(now); else drawHome(now);
}
void render(uint32_t now) {
  nBtn = 0;
  bool ov = activeR >= 0;
  if (ov) drawOverlay(now);
  else switch (scr) {
    case SC_HOME: drawScene(now); drawToast(now); break;
    case SC_MODES: drawModes(now); break;
    case SC_WORLD: drawWorld(now); break;
    case SC_SETCAT: drawSetCat(now); break;
    case SC_SETLIST: drawSetList(now); break;
    case SC_PERM: drawPerm(now); break;
    case SC_CALIB: drawCalib(now); break;
    case SC_WORK: drawWork(now); drawToast(now, 58); break;
    case SC_WDETAIL: drawWorkDetail(now); break;
    case SC_LMENU: drawLockMenu(now); break;
    case SC_LDETAIL: drawLockDetail(now); break;
    case SC_LCUSTOM: drawLockCustom(now); break;
    case SC_LRUN: drawLockRun(now); break;
  }
  gfx->flush();
}

// ---------- actions ----------
int lastTapX = 120;
void goHome() { enterMode(MD_HOME); scr = SC_HOME; dlg = 0; }
void startWorkCam() { camWanted = true; calPct = 0; calDone = false; scr = SC_CALIB; calEnter = 0; sendCamReq(); }
void doAction(int id) {
  uint32_t now = millis();
  if (id >= B_ROW && id < B_ROWM) { if (scr == SC_SETLIST) settingsAct(setCat, id - B_ROW, lastTapX < 110 ? -1 : 1); return; }
  if (id >= B_LROW && id < B_LROW + 7) { selTech = id - B_LROW; scr = SC_LDETAIL; return; }
  if (id >= B_CAT && id < B_CAT + 5) { setCat = id - B_CAT; scr = SC_SETLIST; scrollY = 0; scrollV = 0; return; }
  switch (id) {
    case B_MWORK: enterMode(MD_WORK); break;
    case B_MMUSIC: enterMode(MD_MUSIC); break;
    case B_MCHILL: enterMode(MD_CHILL); break;
    case B_MLOCK: enterMode(MD_LOCK); break;
    case B_SETTINGS: scrBack = scr; scr = SC_SETCAT; break;
    case B_MORE: scr = SC_MODES; break;
    case B_MPLAY: txLine("EVT:media:toggle"); if (!musicNow(now)) toastSet("No music session", 1800); break;
    case B_MNEXT: txLine("EVT:media:next"); break;
    case B_MPREV: txLine("EVT:media:prev"); break;
    case B_HOME: goHome(); break;
    case B_BACK:
      if (scr == SC_SETLIST) { scr = SC_SETCAT; scrollY = 0; }
      else if (scr == SC_SETCAT) { scr = scrBack; saveCfg(); }
      else if (scr == SC_LDETAIL || scr == SC_LCUSTOM) { scr = SC_LMENU; }
      else if (scr == SC_WDETAIL) scr = SC_WORK;
      break;
    case B_DONE:
      if (activeR == R_EYES && !eyeEnd) { eyeEnd = now + 20000; } else ackReminder(now); break;
    case B_SNOOZE: snoozeReminder(now); break;
    case B_SKIP: skipReminder(now); break;
    case B_PAUSE: if (mode == MD_WORK) pauseWork(now); else lockPause(now); break;
    case B_EXIT: if (mode == MD_LOCK && lActive) dlg = 1; else goHome(); break;
    case B_COFFEE: logCoffee(now); break;
    case B_CAMICON: scr = SC_WDETAIL; break;
    case B_RECAL: if (camShouldRun()) { txLine("EVT:cam:recal"); startWorkCam(); } else toastSet("Camera is off", 1800); break;
    case B_ALLOW: cfg.camPerm = 1; saveCfg(); startWorkCam(); break;
    case B_NOCAM: cfg.camPerm = 2; saveCfg(); camWanted = false; scr = SC_WORK; sendCamReq(); break;
    case B_CALSKIP: scr = SC_WORK; break;
    case B_LSTART:
      if (scr == SC_LDETAIL && selTech == 6) scr = SC_LCUSTOM;
      else { techIdx = selTech; lRound = 1; lWorkMs = 0; lTotalMs = 0; sessRounds = 0; scr = SC_LRUN; lockBeginFocus(now); activeR = -1; }
      break;
    case B_LMINUS: customWork = imax(5, customWork - 5); break;
    case B_LPLUS: customWork = imin(120, customWork + 5); break;
    case B_BMINUS: customBreak = imax(1, customBreak - 1); break;
    case B_BPLUS: customBreak = imin(30, customBreak + 1); break;
    case B_LNEXT: lRound++; lockBeginFocus(now); break;
    case B_LBREAK: if (lPhase == LP_FLOW) lockFocusDone(now); else lockBeginBreak(now, lockBreakMinutes()); break;
    case B_LEND: lockEnd(now); break;
    case B_LAGAIN: scr = SC_LMENU; lPhase = LP_FOCUS; lActive = false; scrollY = 0; break;
    case B_BDONE: bannerAct(0, now); break;
    case B_BLATER: bannerAct(1, now); break;
    case B_DKEEP: dlg = 0; break;
    case B_DEND: lockEnd(now); break;
    case B_DEXIT: if (mode == MD_LOCK && lActive) lockEnd(now); goHome(); break;
  }
}
void petTap(int x, int y, uint32_t now) {
  if (now - tapWindow > 2500) { tapCount = 0; tapWindow = now; }
  tapCount++;
  if (tapCount >= 5) { tapCount = 0; setMood(6, 2000); return; }
  hopUntil = now + 420; nextHop = now + 20000;
  setMood(y < 110 ? 6 : 5, 1800);
}

// ---------- touch ----------
bool readTouch(int &x, int &y) {
#if TOUCH_USE_INT
  if (digitalRead(TOUCH_INT) != LOW) return false;
#endif
  if (Wire.requestFrom((uint8_t)TOUCH_ADDR, (uint8_t)5) != 5) return false;
  uint8_t b[5]; for (int i = 0; i < 5; i++) b[i] = Wire.read();
  if (b[0] != 0x01) return false;
  x = b[2]; y = b[4];
#if TOUCH_FLIP_X
  x = 239 - x;
#endif
#if TOUCH_FLIP_Y
  y = 239 - y;
#endif
  return true;
}
bool homeGroup() { return (scr == SC_HOME || scr == SC_MODES || scr == SC_WORLD) && mode != MD_WORK && mode != MD_LOCK; }
bool listScreen() { return scr == SC_SETLIST || scr == SC_LMENU; }
void swipe(int dx) {
  if (activeR >= 0) return;
  if (homeGroup()) { int i = (scr == SC_HOME) ? 0 : (scr == SC_MODES ? 1 : 2); i = (i + (dx < 0 ? 1 : 2)) % 3; scr = i == 0 ? SC_HOME : (i == 1 ? SC_MODES : SC_WORLD); }
  else if (dx > 0 && (scr == SC_SETLIST || scr == SC_SETCAT || scr == SC_LDETAIL || scr == SC_LCUSTOM || scr == SC_WDETAIL)) doAction(B_BACK);
}
void handleTouch(uint32_t now) {
  if (now - lastTouchPoll < 12) return;
  lastTouchPoll = now;
  int x, y;
  if (readTouch(x, y)) {
    if (!touchDown) { touchDown = true; sx = x; sy = y; lastY = y; axis = 0; touchStart = now; scrollV = 0; pressedId = hitTest(x, y); lastTapX = x; }
    lx_ = x; ly_ = y; lastTouchSeen = now;
    int mvx = abs(x - sx), mvy = abs(y - sy);
    if (!axis && (mvx > 10 || mvy > 10)) { axis = mvx > mvy ? 'x' : 'y'; pressedId = 0; }
    if (axis == 'y' && listScreen() && dlg == 0) { scrollV = (float)(lastY - y); scrollY += scrollV; }
    lastY = y;
    if (scr == SC_HOME && activeR < 0 && mode == MD_HOME) { gazeTX = constrain((x - 120) / 40.0f, -2.0f, 2.0f); nextDrift = now + 4000; }
  } else if (touchDown && now - lastTouchSeen > 60) {
    touchDown = false;
    int dx = lx_ - sx, dy = ly_ - sy;
    if (axis == 'x' && abs(dx) > 36) swipe(dx);
    else if (!axis && lastTouchSeen - touchStart < 800) {
      int id = hitTest(lx_, ly_);
      if (id && id == pressedId) { flashId = id; flashUntil = now + 140; doAction(id); }
      else if (!id && scr == SC_HOME && activeR < 0) petTap(lx_, ly_, now);
    }
    (void)dy; pressedId = 0; axis = 0;
  }
  if (!touchDown && listScreen() && fabsf(scrollV) > 0.4f) { scrollY += scrollV; scrollV *= 0.9f; if (scrollY < 0 || scrollY > scrollMax) scrollV = 0; }
}

// ---------- serial from laptop ----------
void handleLine(char *s) {
  uint32_t now = millis();
  lastRx = now; everLinked = true;
  if (!strncmp(s, "EPOCH:", 6)) setEpoch((uint32_t)strtoul(s + 6, NULL, 10));
  else if (!strncmp(s, "TZ:", 3)) {
    char *bar = strchr(s + 3, '|'); if (bar) { *bar = 0; strncpy(homeName, bar + 1, sizeof(homeName) - 1); }
    strncpy(homeTz, s + 3, sizeof(homeTz) - 1); lastClockEpoch = 0;
  }
  else if (!strncmp(s, "LOC:", 4)) { strncpy(locName, s + 4, sizeof(locName) - 1); }
  else if (!strncmp(s, "W:", 2)) {
    if (s[2] == '-' && s[3] == '-') { wxHave = false; return; }
    char *e; const char *q = s + 2;
    float t = strtof(q, &e); if (*e != ',') return; q = e + 1;
    int code = (int)strtol(q, &e, 10); if (*e != ',') return; q = e + 1;
    int day = (int)strtol(q, &e, 10); if (*e != ',') return; q = e + 1;
    float hi = strtof(q, &e); if (*e != ',') return; q = e + 1;
    float lo = strtof(q, &e);
    wxT = t; wxCode = code; wxDay = day; wxHi = hi; wxLo = lo; wxHave = true; wxAt = now;
  }
  else if (!strncmp(s, "CAM:", 4)) { strncpy(camState, s + 4, sizeof(camState) - 1); camState[sizeof(camState) - 1] = 0; if (strcmp(camState, "on")) calPct = -1; }
  else if (!strncmp(s, "CAL:", 4)) {
    if (!strcmp(s + 4, "done")) { calDone = true; calPct = 100; calDoneAt = now; }
    else if (!strcmp(s + 4, "fail")) { calDone = false; calPct = 0; }
    else { calDone = false; calPct = atoi(s + 4); }
  }
  else if (!strncmp(s, "PS:", 3)) {
    const char *v = s + 3;
    if (!strcmp(v, "bad")) postureEvent(true, now);
    else if (!strcmp(v, "ok")) postureEvent(false, now);
    else if (!strcmp(v, "seen")) lastSeen = now;
    else if (!strcmp(v, "low")) lastLow = now;
    else if (!strcmp(v, "recal")) { if (mode == MD_WORK) toastSet("Camera moved", 2500); calDone = false; calPct = 0; }
    else if (!strcmp(v, "away")) { if (!userAway) { userAway = true; awayAt = now; } }
    else if (!strcmp(v, "back")) userAway = false;
  }
  else if (!strncmp(s, "MUS:", 4)) { const char *v = s + 4; musicErr = !strcmp(v, "setup") ? 1 : 0; musicState = !strcmp(v, "playing") ? 2 : (!strcmp(v, "paused") ? 1 : 0); mAt = now; if (!musicState) { mTitle[0] = 0; mArtist[0] = 0; } }
  else if (!strncmp(s, "MT:", 3)) {
    char *bar = strchr(s + 3, '|'); if (bar) *bar = 0;
    snprintf(mTitle, sizeof(mTitle), "%s", s + 3); snprintf(mArtist, sizeof(mArtist), "%s", bar ? bar + 1 : ""); mAt = now;
  }
  else if (!strncmp(s, "PH:", 3)) { if (mode == MD_WORK && cfg.phone && due(now, postureCool) && !rem[R_PHONE].pend) rem[R_PHONE].pend = true; }
  else if (!strcmp(s, "HELLO")) { sendState(); txLine("EVT:need"); }
}
void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { lineBuf[lineLen] = 0; if (lineLen) handleLine(lineBuf); lineLen = 0; }
    else if (c != '\r' && lineLen < (int)sizeof(lineBuf) - 1) lineBuf[lineLen++] = c;
  }
}
void linkTick(uint32_t now) {
  if (now - lastHb > 2000) { lastHb = now; txLine("EVT:hb"); }
  if (now - lastNeed > 5000) { lastNeed = now; bool up = linkedNow(now); if (!timeOk || !wxHave || !up) txLine(up ? "EVT:need" : "EVT:hello"); }
}

void setup() {
  Serial.begin(115200);
  Wire.begin(); Wire.setClock(400000);
  pinMode(TOUCH_INT, INPUT_PULLUP);
  prefs.begin("deskmate", false); loadCfg();
  initBacklight();
  if (!gfx->begin()) txLine("canvas failed - set Tools > PSRAM > OPI PSRAM");
  gfx->fillScreen(K_MID); gfx->flush();
  randomSeed(micros()); ringInit();
  for (int i = 0; i < 14; i++) { drops[i].x = 20 + (i * 37) % 200; drops[i].y = 20 + (i * 29) % 150; flakes[i].x = 24 + (i * 41) % 190; flakes[i].y = 18 + (i * 23) % 150; }
  setenv("TZ", homeTz, 1); tzset();
  scheduleAll(millis()); envUpdate(); lastEnv = millis();
  txLine("EVT:hello");
}

void loop() {
  uint32_t now = millis();
  readSerial();
  handleTouch(now);
  refreshClocks();
  workTick(now); lockTick(now);
  remindTick(now);
  linkTick(now);
  if (now - lastDraw >= 50) { lastDraw = now; render(now); }
}