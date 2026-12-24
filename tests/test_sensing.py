"""Checks of the sensing code against a simulated strip and string."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from violin_trainer.rig.params import RigParameters
from violin_trainer.sensing.cli import calibrate, compare, open_frequency
from violin_trainer.sensing.pitch import cents, pitch_near
from violin_trainer.sensing.protocol import (
    ADC_MAX, FRAME, PIEZO_RATE, READS_PER_PHASE, TICKS_PER_FRAME, FrameParser, Recording,
)
from violin_trainer.sensing.strip import Calibration, locate, total_ratio

P = RigParameters()
FIRMWARE = Path(__file__).parents[1] / "firmware/rig/src"
SERIES, STRIP, CONTACT = 10e3, 50e3, 300.0  # ohms; contact is for the whole fingertip


def strip_voltages(
    touches: list[tuple[float, float]], contact: float = CONTACT, even: bool = True,
) -> np.ndarray:
    """Solve the driven strip as a resistor ladder, with (start, end) contacts in mm.

    Uneven contacts press hardest in the middle, as a fingertip does.
    """
    fold = P.bed_thickness - P.terminal_height
    x = np.arange(P.bed_start - fold, P.bed_end + fold + 0.125, 0.25)
    link = (len(x) - 1) / STRIP
    to_string = np.zeros(len(x))
    for start, end in touches:
        under = np.flatnonzero((x >= start - 1e-6) & (x <= end + 1e-6))
        middle = np.sin(np.pi * (np.arange(len(under)) + 0.5) / len(under))
        weights = np.ones(len(under)) if even else middle
        to_string[under] += weights / weights.sum() / contact
    result = np.empty((3, 2))
    for phase, (bridge, nut) in enumerate(((1, None), (None, 1), (1, 0))):
        leak, current = to_string.copy(), np.zeros(len(x))
        for node, supply in ((-1, bridge), (0, nut)):
            if supply is not None:
                leak[node] += 1 / SERIES
                current[node] += supply / SERIES
        result[phase] = _ladder_ends(leak, current, link)
    return result


def _ladder_ends(leak: np.ndarray, current: np.ndarray, link: float) -> tuple[float, float]:
    """Voltages at the last and first nodes of a chain, by folding it up from each end."""
    ends = []
    for order in (1, -1):
        conductance, source = 0.0, 0.0
        for g, i in zip(leak[::order].tolist(), current[::order].tolist(), strict=True):
            # Carry the chain so far through one link, then add this node.
            passed = link / (link + conductance)
            conductance, source = conductance * passed + g, source * passed + i
        ends.append(source / conductance)
    return ends[0], ends[1]


def simulated(touches: list[tuple[float, float]], frequency: float, seconds: float = 2) -> Recording:
    """Two plucks of a stopped string, with noise on every reading."""
    rng = np.random.default_rng(1)
    count = round(seconds * PIEZO_RATE / TICKS_PER_FRAME)
    frames = np.zeros(count, FRAME)
    frames["sequence"] = np.arange(count)
    counts = strip_voltages(touches) * ADC_MAX + rng.normal(0, 2, (count, 3, 2))
    frames["strip"] = np.clip(np.round(counts), 0, ADC_MAX) * READS_PER_PHASE
    t = np.arange(count * TICKS_PER_FRAME) / PIEZO_RATE
    sound = np.zeros_like(t)
    for start in (0.3, 1.2):
        after = np.clip(t - start, 0, None)
        for partial, level in ((1, 0.10), (2, 0.15), (3, 0.05)):
            sound += (t >= start) * level * np.exp(-after / 0.12) * np.sin(
                2 * np.pi * partial * frequency * after)
    sound += rng.normal(0, 0.001, len(t))
    frames["piezo"] = np.round((0.5 + sound) * ADC_MAX).reshape(count, -1)
    return Recording(frames)


class SensingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.open = simulated([], 440.0)
        self.calibration = Calibration.nominal(total_ratio(self.open.strip), P)

    def test_edges_do_not_depend_on_finger_width(self) -> None:
        """The reason for reading the unpowered end instead of using the string as a wiper."""
        for edge in (30.0, 110.0, 200.0):
            for width in (2.0, 6.0, 12.0):
                with self.subTest(edge=edge, width=width):
                    contact = locate(strip_voltages([(edge - width, edge)])[None],
                                     self.calibration.total)
                    near = self.calibration.position(contact.bridge_edge)[0]
                    far = self.calibration.position(contact.nut_edge)[0]
                    self.assertAlmostEqual(near, edge, delta=2.0)
                    self.assertAlmostEqual(far, edge - width, delta=2.0)

    def test_held_first_finger_is_seen_behind_the_fourth(self) -> None:
        contact = locate(strip_voltages([(30, 36), (75, 81)])[None], self.calibration.total)
        self.assertAlmostEqual(self.calibration.position(contact.bridge_edge)[0], 81, delta=2)
        self.assertAlmostEqual(self.calibration.position(contact.nut_edge)[0], 30, delta=2)

    def test_untouched_string_reads_as_no_contact(self) -> None:
        self.assertTrue(np.isnan(locate(self.open.strip, self.calibration.total).bridge_edge).all())

    def test_calibrated_strip_agrees_with_piezo(self) -> None:
        presses = [Recording(simulated([(x - 6, x)], 500).frames, position=x)
                   for x in (20.0, 60.0, 110.0, 160.0, 210.0, 260.0)]
        calibration, _ = calibrate(presses, self.calibration.total)
        open_hz = open_frequency(self.open, 440)
        self.assertLess(abs(cents(open_hz, 440)), 0.5)
        for x in (36.0, 90.0, 164.0):
            # Sounding 7 cents sharp, as if the string were also pulled sideways.
            sounding = 440 * P.scale / (P.scale - x) * 2 ** (7 / 1200)
            results = compare(simulated([(x - 8, x)], sounding), calibration, open_hz, P.scale)
            self.assertEqual(len(results), 2)
            for result in results:
                self.assertAlmostEqual(result.error, 7, delta=2)

    def test_pitch_ignores_a_louder_octave(self) -> None:
        t = np.arange(4000) / PIEZO_RATE
        note = 0.2 * np.sin(2 * np.pi * 300 * t) + np.sin(2 * np.pi * 600 * t)
        found = pitch_near(note, PIEZO_RATE, 310)
        assert found is not None
        self.assertLess(abs(cents(found, 300)), 0.5)

    def test_recordings_survive_saving(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.npz"
            Recording(self.open.frames, 40.0, "light").save(path)
            loaded = Recording.load(path)
        self.assertEqual((loaded.position, loaded.note), (40.0, "light"))
        np.testing.assert_array_equal(loaded.frames, self.open.frames)

    @unittest.skipUnless(shutil.which("g++"), "needs g++")
    def test_parser_reads_frames_packed_by_the_firmware(self) -> None:
        """Compile the firmware's own frame code, and damage the stream around it."""
        source = """
            #include "frame.h"
            #include <cstdio>
            int main() {
              for (uint32_t n = 7; n < 10; ++n) {
                Frame f{};
                for (int i = 0; i < kPhases; ++i) { f.strip[i][0] = 100 * i + n; f.strip[i][1] = i; }
                for (int i = 0; i < kTicksPerFrame; ++i) f.piezo[i] = 0x5AA5;  // looks like sync
                seal(f, n);
                fwrite(&f, sizeof f, 1, stdout);
              }
            }"""
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "pack"
            subprocess.run(["g++", "-std=c++17", "-x", "c++", "-", "-I", FIRMWARE, "-o", program],
                           input=source, text=True, check=True)
            stream = subprocess.run([program], capture_output=True, check=True).stdout
        size = FRAME.itemsize
        self.assertEqual(len(stream), 3 * size)
        damaged = bytearray(stream)
        damaged[size + 20] ^= 0xFF
        parser = FrameParser()
        data = b"\xa5" + bytes(damaged)
        found = [frame for i in range(0, len(data), 11) for frame in parser.feed(data[i:i + 11])]
        self.assertEqual([int(frame["sequence"]) for frame in found], [7, 9])
        self.assertEqual(int(found[0]["strip"][2, 0]), 207)


if __name__ == "__main__":
    unittest.main()
