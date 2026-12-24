// Single-string rig: streams raw strip and piezo readings to the laptop, which
// does all the interpretation. Nothing here needs changing between strips.
//
// The string is grounded. The strip is driven in three phases:
//   0  bridge end only: the unpowered nut end reads the voltage at the contact
//   1  nut end only: likewise from the other side
//   2  bridge to nut: with nothing touching, gives the strip's total resistance
#include <ADC.h>
#include <Arduino.h>

#include "frame.h"

// Sensing pins see op-amp followers, not the strip itself.
constexpr int kBridgeSense = A0;
constexpr int kNutSense = A1;
constexpr int kPiezoSense = A2;
// Each drives its end of the strip through the series resistor.
constexpr int kBridgeDrive = 2;
constexpr int kNutDrive = 3;

constexpr uint32_t kQueueLength = 64;  // about 100 ms of frames

ADC adc;
IntervalTimer timer;
Frame queue[kQueueLength];
volatile uint32_t written = 0;  // Frames finished by the timer.
volatile uint32_t taken = 0;    // Frames sent by the loop.
uint32_t sequence = 0;
int tick = 0;

void drive(int phase) {
  // Release both ends first so they never fight.
  pinMode(kBridgeDrive, INPUT);
  pinMode(kNutDrive, INPUT);
  if (phase != 1) {
    digitalWrite(kBridgeDrive, HIGH);
    pinMode(kBridgeDrive, OUTPUT);
  }
  if (phase != 0) {
    digitalWrite(kNutDrive, phase == 1 ? HIGH : LOW);
    pinMode(kNutDrive, OUTPUT);
  }
}

void sample() {
  Frame& frame = queue[written % kQueueLength];
  const int phase = tick / kTicksPerPhase;
  const int step = tick % kTicksPerPhase;

  // Piezo first, so its timing does not depend on the strip.
  frame.piezo[tick] = adc.adc0->analogRead(kPiezoSense);

  // Leave the strip time to settle, then sum the last readings of the phase.
  if (step == 0) frame.strip[phase][0] = frame.strip[phase][1] = 0;
  if (step >= kTicksPerPhase - kReadsPerPhase) {
    const ADC::Sync_result pair = adc.analogSyncRead(kBridgeSense, kNutSense);
    frame.strip[phase][0] += static_cast<uint16_t>(pair.result_adc0);
    frame.strip[phase][1] += static_cast<uint16_t>(pair.result_adc1);
  }
  if (step == kTicksPerPhase - 1) drive((phase + 1) % kPhases);

  if (++tick == kTicksPerFrame) {
    tick = 0;
    seal(frame, sequence++);
    // When the laptop falls behind, reuse this slot; the sequence shows the gap.
    if (written - taken < kQueueLength - 1) written = written + 1;
  }
}

void setup() {
  Serial.begin(115200);  // USB ignores the rate.
  for (ADC_Module* module : {adc.adc0, adc.adc1}) {
    module->setResolution(12);
    module->setAveraging(4);
    module->setConversionSpeed(ADC_CONVERSION_SPEED::HIGH_SPEED);
    module->setSamplingSpeed(ADC_SAMPLING_SPEED::MED_SPEED);
  }
  drive(0);
  timer.begin(sample, kTickMicros);
}

void loop() {
  if (taken == written) return;
  if (!Serial.dtr()) {  // Nobody is listening: drop old frames.
    taken = written;
    return;
  }
  Serial.write(reinterpret_cast<const uint8_t*>(&queue[taken % kQueueLength]), sizeof(Frame));
  taken = taken + 1;
}
