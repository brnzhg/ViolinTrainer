// One frame of raw readings, sent over USB serial. Mirrored by FRAME in
// src/violin_trainer/sensing/protocol.py; tests/test_sensing.py compares them.
#pragma once
#include <stddef.h>
#include <stdint.h>

constexpr int kPhases = 3;            // strip drive patterns, see main.cpp
constexpr int kTicksPerPhase = 10;
constexpr int kTicksPerFrame = kPhases * kTicksPerPhase;
constexpr int kReadsPerPhase = 4;     // summed at the end of each phase
constexpr uint32_t kTickMicros = 50;  // 20 kHz piezo rate

struct __attribute__((packed)) Frame {
  uint8_t sync[2];                    // 0xA5 0x5A
  uint32_t sequence;
  uint16_t strip[kPhases][2];         // sums of readings: bridge end, nut end
  uint16_t piezo[kTicksPerFrame];
  uint16_t crc;                       // of everything before it
};

// CRC-16/CCITT-FALSE.
inline uint16_t crc16(const uint8_t* data, size_t length) {
  uint16_t crc = 0xFFFF;
  while (length--) {
    crc ^= static_cast<uint16_t>(*data++) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
    }
  }
  return crc;
}

inline void seal(Frame& frame, uint32_t sequence) {
  frame.sync[0] = 0xA5;
  frame.sync[1] = 0x5A;
  frame.sequence = sequence;
  frame.crc = crc16(reinterpret_cast<const uint8_t*>(&frame), offsetof(Frame, crc));
}
