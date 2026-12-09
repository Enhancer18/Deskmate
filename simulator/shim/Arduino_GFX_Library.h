// DESKMATE host shim
// -------------------------------------------------------------------------------------------
// Lets the UNMODIFIED firmware (firmware/DESKMATE/DESKMATE.ino) compile and run on a desktop
// (g++) or in a browser (clang -> WebAssembly). It stands in for the Arduino core, the
// Arduino_GFX display driver, the I2C touch controller, Serial and Preferences.
//
// Drawing primitives follow the Adafruit-GFX algorithms that Arduino_GFX also uses, so the
// rendered 240x240 frame matches what the GC9A01 panel shows, pixel for pixel in layout.
// Colours are RGB565 exactly as the firmware writes them.
// -------------------------------------------------------------------------------------------
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <time.h>

// ---- time zones: a small POSIX-TZ engine (same results on desktop and in WebAssembly) ----
extern "C" {
int dm_setenv(const char *name, const char *value, int overwrite);
void dm_tzset(void);
struct tm *dm_localtime_r(const time_t *t, struct tm *out);
}
#define setenv dm_setenv
#define tzset dm_tzset
#define localtime_r dm_localtime_r

// ---- Arduino core ----
typedef bool boolean;
#define GFX_NOT_DEFINED -1
#ifndef DEG_TO_RAD
#define DEG_TO_RAD 0.017453292519943295f
#endif
#define INPUT_PULLUP 2
#define INPUT 0
#define LOW 0
#define HIGH 1
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))

uint32_t millis();
uint32_t micros();
void pinMode(int pin, int mode);
int digitalRead(int pin);
void randomSeed(unsigned long s);
void ledcSetup(int ch, int freq, int bits);
void ledcAttachPin(int pin, int ch);
void ledcWrite(int ch, int duty);

// ---- Serial (USB CDC) ----
class HostSerial {
 public:
  void begin(unsigned long) {}
  int available();
  int read();
  int availableForWrite() { return 4096; }
  void println(const char *s);
};
extern HostSerial Serial;

// ---- fonts (Adafruit GFX format) ----
typedef struct { uint16_t bitmapOffset; uint8_t width, height, xAdvance; int8_t xOffset, yOffset; } GFXglyph;
typedef struct { uint8_t *bitmap; GFXglyph *glyph; uint16_t first, last; uint8_t yAdvance; } GFXfont;

// ---- display ----
class Arduino_DataBus {};
class Arduino_ESP32SPI : public Arduino_DataBus {
 public:
  Arduino_ESP32SPI(int, int, int, int, int) {}
};
class Arduino_GC9A01 {
 public:
  Arduino_GC9A01(Arduino_DataBus *, int, int, bool) {}
};

extern uint16_t dm_panel[240 * 240];   // what the physical panel shows after flush()
extern uint32_t dm_flushes;

class Arduino_Canvas {
 public:
  Arduino_Canvas(int w, int h, Arduino_GC9A01 *) : W(w), H(h) {}
  bool begin() { return true; }
  void flush() { memcpy(dm_panel, fb, sizeof(fb)); dm_flushes++; }

  void drawPixel(int x, int y, uint16_t c) { if (x >= 0 && y >= 0 && x < W && y < H) fb[y * W + x] = c; }
  void fillScreen(uint16_t c) { for (int i = 0; i < W * H; i++) fb[i] = c; }
  void drawFastHLine(int x, int y, int w, uint16_t c) {
    if (w < 0) { x += w + 1; w = -w; }
    for (int i = 0; i < w; i++) drawPixel(x + i, y, c);
  }
  void drawFastVLine(int x, int y, int h, uint16_t c) {
    if (h < 0) { y += h + 1; h = -h; }
    for (int i = 0; i < h; i++) drawPixel(x, y + i, c);
  }
  void fillRect(int x, int y, int w, int h, uint16_t c) {
    if (w < 0) { x += w + 1; w = -w; }
    if (h < 0) { y += h + 1; h = -h; }
    int x0 = x < 0 ? 0 : x, y0 = y < 0 ? 0 : y, x1 = x + w > W ? W : x + w, y1 = y + h > H ? H : y + h;
    for (int yy = y0; yy < y1; yy++) for (int xx = x0; xx < x1; xx++) fb[yy * W + xx] = c;
  }
  void drawLine(int x0, int y0, int x1, int y1, uint16_t c) {
    if (x0 == x1) { if (y0 > y1) swp(y0, y1); drawFastVLine(x0, y0, y1 - y0 + 1, c); return; }
    if (y0 == y1) { if (x0 > x1) swp(x0, x1); drawFastHLine(x0, y0, x1 - x0 + 1, c); return; }
    bool steep = abs(y1 - y0) > abs(x1 - x0);
    if (steep) { swp(x0, y0); swp(x1, y1); }
    if (x0 > x1) { swp(x0, x1); swp(y0, y1); }
    int dx = x1 - x0, dy = abs(y1 - y0), err = dx / 2, ys = y0 < y1 ? 1 : -1;
    for (; x0 <= x1; x0++) {
      if (steep) drawPixel(y0, x0, c); else drawPixel(x0, y0, c);
      err -= dy; if (err < 0) { y0 += ys; err += dx; }
    }
  }
  void fillCircle(int x0, int y0, int r, uint16_t c) { drawFastVLine(x0, y0 - r, 2 * r + 1, c); fillCircleHelper(x0, y0, r, 3, 0, c); }
  void fillRoundRect(int x, int y, int w, int h, int r, uint16_t c) {
    int mr = ((w < h) ? w : h) / 2; if (r > mr) r = mr;
    fillRect(x + r, y, w - 2 * r, h, c);
    fillCircleHelper(x + w - r - 1, y + r, r, 1, h - 2 * r - 1, c);
    fillCircleHelper(x + r, y + r, r, 2, h - 2 * r - 1, c);
  }
  void drawRoundRect(int x, int y, int w, int h, int r, uint16_t c) {
    int mr = ((w < h) ? w : h) / 2; if (r > mr) r = mr;
    drawFastHLine(x + r, y, w - 2 * r, c); drawFastHLine(x + r, y + h - 1, w - 2 * r, c);
    drawFastVLine(x, y + r, h - 2 * r, c); drawFastVLine(x + w - 1, y + r, h - 2 * r, c);
    circleHelper(x + r, y + r, r, 1, c); circleHelper(x + w - r - 1, y + r, r, 2, c);
    circleHelper(x + w - r - 1, y + h - r - 1, r, 4, c); circleHelper(x + r, y + h - r - 1, r, 8, c);
  }
  void fillTriangle(int x0, int y0, int x1, int y1, int x2, int y2, uint16_t c) {
    int a, b, y, last;
    if (y0 > y1) { swp(y0, y1); swp(x0, x1); }
    if (y1 > y2) { swp(y2, y1); swp(x2, x1); }
    if (y0 > y1) { swp(y0, y1); swp(x0, x1); }
    if (y0 == y2) {
      a = b = x0; if (x1 < a) a = x1; else if (x1 > b) b = x1; if (x2 < a) a = x2; else if (x2 > b) b = x2;
      drawFastHLine(a, y0, b - a + 1, c); return;
    }
    int dx01 = x1 - x0, dy01 = y1 - y0, dx02 = x2 - x0, dy02 = y2 - y0, dx12 = x2 - x1, dy12 = y2 - y1;
    int32_t sa = 0, sb = 0;
    last = (y1 == y2) ? y1 : y1 - 1;
    for (y = y0; y <= last; y++) { a = x0 + sa / dy01; b = x0 + sb / dy02; sa += dx01; sb += dx02; if (a > b) swp(a, b); drawFastHLine(a, y, b - a + 1, c); }
    sa = (int32_t)dx12 * (y - y1); sb = (int32_t)dx02 * (y - y0);
    for (; y <= y2; y++) { a = x1 + sa / dy12; b = x0 + sb / dy02; sa += dx12; sb += dx02; if (a > b) swp(a, b); drawFastHLine(a, y, b - a + 1, c); }
  }

  // text: custom GFX fonts, baseline at the cursor (Adafruit semantics)
  void setFont(const GFXfont *f) { font = f; }
  void setTextColor(uint16_t c) { tc = c; }
  void setTextSize(int s) { ts = s; }
  void setCursor(int x, int y) { cx = x; cy = y; }
  void print(const char *s) { while (*s) write((uint8_t)*s++); }

 private:
  int W, H, cx = 0, cy = 0, ts = 1; uint16_t tc = 0xFFFF; const GFXfont *font = nullptr;
  uint16_t fb[240 * 240];
  template <class T> static void swp(T &a, T &b) { T t = a; a = b; b = t; }
  void write(uint8_t ch) {
    if (!font) { cx += 6 * ts; return; }          // classic 5x7 font is never used by DESKMATE
    if (ch == '\n') { cx = 0; cy += font->yAdvance; return; }
    if (ch < font->first || ch > font->last) return;
    const GFXglyph &g = font->glyph[ch - font->first];
    const uint8_t *bm = font->bitmap; uint16_t bo = g.bitmapOffset; uint8_t bits = 0, bit = 0;
    for (int yy = 0; yy < g.height; yy++)
      for (int xx = 0; xx < g.width; xx++) {
        if (!(bit++ & 7)) bits = bm[bo++];
        if (bits & 0x80) drawPixel(cx + g.xOffset + xx, cy + g.yOffset + yy, tc);
        bits <<= 1;
      }
    cx += g.xAdvance;
  }
  void fillCircleHelper(int x0, int y0, int r, int corners, int delta, uint16_t c) {
    int f = 1 - r, ddx = 1, ddy = -2 * r, x = 0, y = r, px = x, py = y;
    delta++;
    while (x < y) {
      if (f >= 0) { y--; ddy += 2; f += ddy; }
      x++; ddx += 2; f += ddx;
      if (x < (y + 1)) { if (corners & 1) drawFastVLine(x0 + x, y0 - y, 2 * y + delta, c); if (corners & 2) drawFastVLine(x0 - x, y0 - y, 2 * y + delta, c); }
      if (y != py) { if (corners & 1) drawFastVLine(x0 + py, y0 - px, 2 * px + delta, c); if (corners & 2) drawFastVLine(x0 - py, y0 - px, 2 * px + delta, c); py = y; }
      px = x;
    }
  }
  void circleHelper(int x0, int y0, int r, int corner, uint16_t c) {
    int f = 1 - r, ddx = 1, ddy = -2 * r, x = 0, y = r;
    while (x < y) {
      if (f >= 0) { y--; ddy += 2; f += ddy; }
      x++; ddx += 2; f += ddx;
      if (corner & 4) { drawPixel(x0 + x, y0 + y, c); drawPixel(x0 + y, y0 + x, c); }
      if (corner & 2) { drawPixel(x0 + x, y0 - y, c); drawPixel(x0 + y, y0 - x, c); }
      if (corner & 8) { drawPixel(x0 - y, y0 + x, c); drawPixel(x0 - x, y0 + y, c); }
      if (corner & 1) { drawPixel(x0 - y, y0 - x, c); drawPixel(x0 - x, y0 - y, c); }
    }
  }
};
