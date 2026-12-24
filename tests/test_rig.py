"""Smoke checks for the rig; inspect evolving geometry in renders."""

import unittest

from violin_trainer.rig.assembly import clashes, printed_parts, purchased_parts
from violin_trainer.rig.params import RigParameters
from violin_trainer.rig.parts import saddle


class RigTests(unittest.TestCase):
    def test_nothing_clashes_along_the_fingerboard(self) -> None:
        """Catch parts, screws or the press tool running into each other."""
        p = RigParameters()
        for press_at in (p.peg_positions[0], p.peg_positions[-1]):
            with self.subTest(press_at=press_at):
                self.assertEqual(clashes([*printed_parts(p, press_at), *purchased_parts(p, press_at)]), [])

    def test_clash_check_sees_contained_parts(self) -> None:
        """Bounding boxes that contain each other must still be compared."""
        p = RigParameters()
        part = saddle(p)
        self.assertEqual(len(clashes([part, saddle(p)])), 1)
        inner = part.scale(0.5).translate(part.center() * 0.5)
        self.assertEqual(len(clashes([part, inner])), 1)

    def test_press_pins_engage_before_the_blade_touches(self) -> None:
        p = RigParameters()
        for x in p.peg_positions:
            lift = p.string_underside(x) - p.bed_thickness
            pin_tip = p.platform_z + p.peg_socket - p.peg_length + lift
            self.assertLess(pin_tip, p.bed_thickness - 1)
        self.assertGreater(p.platform_z + p.peg_socket - p.peg_length,
                           p.bed_thickness - p.peg_hole_depth)


if __name__ == "__main__":
    unittest.main()
