"""Trace the breadboard layout against the intended circuit and the firmware's pins."""

import re
import unittest
from collections import Counter
from pathlib import Path

from violin_trainer.rig.wiring import holes, nets

FIRMWARE = Path(__file__).parents[1] / "firmware/rig/src/main.cpp"
ANALOG = {"A0": "14", "A1": "15", "A2": "16"}  # Teensy 4.1's digital names for them


def firmware_pin(name: str) -> str:
    found = re.search(rf"constexpr int {name} = (\w+);", FIRMWARE.read_text())
    assert found is not None
    return f"Teensy {ANALOG.get(found[1], found[1])}"


class WiringTests(unittest.TestCase):
    def test_layout_is_the_intended_circuit(self) -> None:
        circuit = {frozenset(net) for net in (
            {"Teensy 3.3V", "MCP6004 VDD", "R3 1", "D1 cathode", "C1 1"},
            {"Teensy GND", "MCP6004 VSS", "MCP6004 IND+", "R4 2", "D2 anode", "C1 2",
             "string (nut rod)", "piezo, brass"},
            {firmware_pin("kBridgeDrive"), "R1 1"},
            {"R1 2", "strip, bridge end", "MCP6004 INA+"},
            {"MCP6004 OUTA", "MCP6004 INA-", firmware_pin("kBridgeSense")},
            {firmware_pin("kNutDrive"), "R2 1"},
            {"R2 2", "strip, nut end", "MCP6004 INB+"},
            {"MCP6004 OUTB", "MCP6004 INB-", firmware_pin("kNutSense")},
            {"piezo, ceramic", "R3 2", "R4 1", "D1 anode", "D2 cathode", "MCP6004 INC+"},
            {"MCP6004 OUTC", "MCP6004 INC-", firmware_pin("kPiezoSense")},
            {"MCP6004 OUTD", "MCP6004 IND-"},
        )}
        traced = nets()
        unused = {net for net in traced if len(net) == 1 and next(iter(net)).startswith("Teensy")}
        self.assertEqual(traced - unused, circuit)

    def test_each_hole_takes_one_lead(self) -> None:
        self.assertEqual([hole for hole, count in Counter(holes()).items() if count > 1], [])


if __name__ == "__main__":
    unittest.main()
