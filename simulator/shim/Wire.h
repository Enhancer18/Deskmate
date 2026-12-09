// DESKMATE host shim: I2C touch controller (Round Display, address 0x2E).
#pragma once
#include <stdint.h>
class HostWire {
 public:
  void begin() {}
  void setClock(uint32_t) {}
  int requestFrom(uint8_t addr, uint8_t n);
  int read();
};
extern HostWire Wire;
