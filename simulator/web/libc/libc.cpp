// Minimal freestanding C library for running the DESKMATE firmware in WebAssembly.
// Only what the firmware and the host shim actually call.
#include <stddef.h>
#include <stdint.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <math.h>

extern "C" {
// ---- memory: bump allocator over a static heap (the firmware allocates 4 objects at start-up)
static unsigned char heap[1 << 20]; static size_t heapUsed = 0;
void *malloc(size_t n) { n = (n + 15) & ~(size_t)15; if (heapUsed + n > sizeof(heap)) return 0; void *p = heap + heapUsed; heapUsed += n; return p; }
void free(void *) {}
void *memcpy(void *d, const void *s, size_t n) { unsigned char *a = (unsigned char *)d; const unsigned char *b = (const unsigned char *)s; while (n--) *a++ = *b++; return d; }
void *memmove(void *d, const void *s, size_t n) {
  unsigned char *a = (unsigned char *)d; const unsigned char *b = (const unsigned char *)s;
  if (a < b) while (n--) *a++ = *b++; else { a += n; b += n; while (n--) *--a = *--b; }
  return d;
}
void *memset(void *d, int c, size_t n) { unsigned char *a = (unsigned char *)d; while (n--) *a++ = (unsigned char)c; return d; }
int memcmp(const void *x, const void *y, size_t n) { const unsigned char *a = (const unsigned char *)x, *b = (const unsigned char *)y; for (; n; n--, a++, b++) if (*a != *b) return *a - *b; return 0; }
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
int strcmp(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return (unsigned char)*a - (unsigned char)*b; }
int strncmp(const char *a, const char *b, size_t n) { for (; n; n--, a++, b++) { if (*a != *b) return (unsigned char)*a - (unsigned char)*b; if (!*a) return 0; } return 0; }
char *strcpy(char *d, const char *s) { char *r = d; while ((*d++ = *s++)); return r; }
char *strncpy(char *d, const char *s, size_t n) { size_t i = 0; for (; i < n && s[i]; i++) d[i] = s[i]; for (; i < n; i++) d[i] = 0; return d; }
char *strcat(char *d, const char *s) { strcpy(d + strlen(d), s); return d; }
char *strchr(const char *s, int c) { for (;; s++) { if (*s == (char)c) return (char *)s; if (!*s) return 0; } }

// ---- numbers
static int isws(char c) { return c == ' ' || c == '\t' || c == '\n' || c == '\r'; }
unsigned long strtoul(const char *s, char **e, int base) {
  (void)base; while (isws(*s)) s++; unsigned long v = 0;
  while (*s >= '0' && *s <= '9') v = v * 10 + (unsigned long)(*s++ - '0');
  if (e) *e = (char *)s; return v;
}
long strtol(const char *s, char **e, int base) {
  while (isws(*s)) s++; int neg = 0; if (*s == '-' || *s == '+') neg = *s++ == '-';
  long v = (long)strtoul(s, e, base); return neg ? -v : v;
}
float strtof(const char *s, char **e) {
  while (isws(*s)) s++; int neg = 0; if (*s == '-' || *s == '+') neg = *s++ == '-';
  double v = 0; while (*s >= '0' && *s <= '9') v = v * 10 + (*s++ - '0');
  if (*s == '.') { s++; double f = 0.1; while (*s >= '0' && *s <= '9') { v += (*s++ - '0') * f; f *= 0.1; } }
  if (e) *e = (char *)s; return (float)(neg ? -v : v);
}
int atoi(const char *s) { return (int)strtol(s, 0, 10); }
int abs(int x) { return x < 0 ? -x : x; }
long labs(long x) { return x < 0 ? -x : x; }

// ---- math (sin/cos come from the browser's Math via imports)
__attribute__((import_module("env"), import_name("js_sin"))) double js_sin(double);
__attribute__((import_module("env"), import_name("js_cos"))) double js_cos(double);
float sinf(float x) { return (float)js_sin(x); }
float cosf(float x) { return (float)js_cos(x); }
float sqrtf(float x) { return __builtin_sqrtf(x); }
float fabsf(float x) { return __builtin_fabsf(x); }
long lroundf(float x) { return x >= 0 ? (long)(x + 0.5f) : -(long)(-x + 0.5f); }

// ---- printf subset: %d %ld %lu %u %s %c %% with flags 0, width, .precision (for %s)
static void put(char *b, size_t n, size_t *i, char c) { if (*i + 1 < n) b[*i] = c; (*i)++; }
int vsnprintf(char *buf, size_t n, const char *f, va_list ap) {
  size_t i = 0;
  for (; *f; f++) {
    if (*f != '%') { put(buf, n, &i, *f); continue; }
    f++; int zero = 0, width = 0, prec = -1, lng = 0;
    if (*f == '%') { put(buf, n, &i, '%'); continue; }
    if (*f == '0') { zero = 1; f++; }
    while (*f >= '0' && *f <= '9') width = width * 10 + (*f++ - '0');
    if (*f == '.') { f++; prec = 0; while (*f >= '0' && *f <= '9') prec = prec * 10 + (*f++ - '0'); }
    while (*f == 'l') { lng++; f++; }
    char tmp[32]; int len = 0; const char *str = tmp;
    if (*f == 'd' || *f == 'i' || *f == 'u') {
      long long v = (*f == 'u') ? (long long)(lng ? va_arg(ap, unsigned long) : va_arg(ap, unsigned)) : (lng ? va_arg(ap, long) : va_arg(ap, int));
      int neg = v < 0; unsigned long long u = neg ? (unsigned long long)(-v) : (unsigned long long)v;
      char r[24]; int k = 0; do { r[k++] = (char)('0' + u % 10); u /= 10; } while (u);
      if (neg) tmp[len++] = '-';
      int pad = width - k - neg; if (zero) while (pad-- > 0) tmp[len++] = '0';
      while (k) tmp[len++] = r[--k];
      if (!zero) { int sp = width - len; while (sp-- > 0) put(buf, n, &i, ' '); }
    } else if (*f == 'c') { tmp[len++] = (char)va_arg(ap, int); }
    else if (*f == 's') { str = va_arg(ap, const char *); if (!str) str = "(null)"; len = (int)strlen(str); if (prec >= 0 && len > prec) len = prec;
      int sp = width - len; while (sp-- > 0) put(buf, n, &i, ' '); }
    for (int k = 0; k < len; k++) put(buf, n, &i, str[k]);
  }
  if (n) buf[i < n ? i : n - 1] = 0;
  return (int)i;
}
int snprintf(char *buf, size_t n, const char *f, ...) { va_list ap; va_start(ap, f); int r = vsnprintf(buf, n, f, ap); va_end(ap); return r; }

// ---- C++ runtime bits
int __cxa_atexit(void (*)(void *), void *, void *) { return 0; }
void *__dso_handle = 0;
void __cxa_pure_virtual() {}
}
void *operator new(size_t n) { return malloc(n); }
void *operator new[](size_t n) { return malloc(n); }
void operator delete(void *) noexcept {}
void operator delete(void *, size_t) noexcept {}
void operator delete[](void *) noexcept {}
