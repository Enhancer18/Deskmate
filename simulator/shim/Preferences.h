// DESKMATE host shim: ESP32 Preferences (flash key/value store) kept in memory.
#pragma once
#include <stdint.h>
#include <string.h>
class Preferences {
 public:
  bool begin(const char *, bool) { return true; }
  uint8_t getUChar(const char *k, uint8_t d) { return (uint8_t)get(k, d); }
  void putUChar(const char *k, uint8_t v) { put(k, v); }
  bool getBool(const char *k, bool d) { return get(k, d) != 0; }
  void putBool(const char *k, bool v) { put(k, v); }
  int getInt(const char *k, int d) { return (int)get(k, d); }
  void putInt(const char *k, int v) { put(k, v); }
  long getLong(const char *k, long d) { return (long)get(k, d); }
  void putLong(const char *k, long v) { put(k, v); }
  void clear() { n = 0; }

 private:
  struct KV { char k[16]; long long v; };
  KV kv[48]; int n = 0;
  long long get(const char *k, long long d) { for (int i = 0; i < n; i++) if (!strcmp(kv[i].k, k)) return kv[i].v; return d; }
  void put(const char *k, long long v) {
    for (int i = 0; i < n; i++) if (!strcmp(kv[i].k, k)) { kv[i].v = v; return; }
    if (n < 48) { strncpy(kv[n].k, k, 15); kv[n].k[15] = 0; kv[n].v = v; n++; }
  }
};
