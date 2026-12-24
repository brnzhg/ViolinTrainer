"""Dimensions of the single-string rig, in millimeters.

Rig frame: x runs along the string from the nut's crown (0) to the bridge's
(``scale``), y is across, and z is up from the top face of the extrusion. Every
part is modeled in place in this frame.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RigParameters:
    # String. The string's underside follows a straight line between the crowns.
    scale: float = 328.0
    nut_clearance: float = 0.5         # string above the strip at the nut
    end_clearance: float = 4.0         # and at the end of the fingerboard
    string_diameter: float = 0.7
    # Real afterlength, so the silk at the ball end stops short of the bridge
    # and the bare winding touches the contact rod.
    afterlength: float = 55.0

    # 20x40 extrusion lying flat, with a slot on each side of the string.
    extrusion_length: float = 500.0
    extrusion_start: float = -70.0
    extrusion_width: float = 40.0
    extrusion_height: float = 20.0
    slot_offset: float = 10.0

    # Fasteners and fits.
    m5_clearance: float = 5.5
    m5_button_head: float = 9.5
    m5_countersink: float = 10.6
    m3_insert_hole: float = 4.0
    m3_insert_depth: float = 7.0
    terminal_height: float = 4.5       # M3 strip terminals on the bed's end faces

    # Fingerboard bed.
    bed_start: float = 2.0
    bed_end: float = 270.0
    bed_thickness: float = 12.0
    bed_end_radius: float = 1.5        # the strip bends over this
    strip_width: float = 6.4           # for strips cut to 6
    strip_recess: float = 0.2          # one layer; the strip and its tape fill it
    bed_screws: tuple[float, ...] = (25.0, 95.0, 175.0, 245.0)
    peg_pitch: float = 10.0
    peg_offset: float = 16.5
    peg_diameter: float = 4.0          # steel dowel pins, 4 x 20
    peg_clearance: float = 0.2
    peg_hole_depth: float = 6.0

    # Press tool. Short enough that its pins enter the bed before the blade
    # reaches the string, even at the bridge end.
    peg_length: float = 20.0
    peg_socket: float = 5.0
    blade_height: float = 9.0

    # Bases of the head, tail and magnet blocks.
    base_thickness: float = 4.0

    # Head: nut and a guitar tuner on its side, with its post across the string.
    head_start: float = -64.0
    head_screws: tuple[float, ...] = (-15.0, -31.0)
    rod_diameter: float = 3.0          # brass contact rods at the nut and bridge
    string_slot: float = 1.6
    tuner_x: float = -46.0
    tuner_z: float = 9.0
    tuner_hole: float = 10.2
    tuner_post_diameter: float = 6.0
    tuner_reach: float = 24.0          # tuner's seat to the string hole in its post
    cheek_thickness: float = 9.0

    # Tail: piezo under a floating saddle, then the ball-end anchor.
    tail_start: float = 312.0
    piezo_diameter: float = 27.0
    piezo_thickness: float = 0.5
    piezo_clearance: float = 0.6
    pocket_wall_top: float = 9.0
    tail_screws: tuple[float, ...] = (353.0, 371.0)
    anchor_height: float = 6.5         # string axis at the anchor
    anchor_thickness: float = 10.0
    ball_diameter: float = 5.0

    # Magnets flanking the string, 20 x 10 x 5, opposite poles facing.
    magnet_x: float = 299.0
    magnet: tuple[float, float, float] = (20.0, 5.0, 10.0)  # x, y, z
    magnet_clearance: float = 0.3
    magnet_gap: float = 8.0            # open space around the string
    magnet_web: float = 1.2
    magnet_flange: float = 13.0

    def string_underside(self, x: float) -> float:
        """Height of the open string's underside between the nut and bridge."""
        slope = (self.end_clearance - self.nut_clearance) / self.bed_end
        return self.bed_thickness + self.nut_clearance + slope * x

    @property
    def peg_positions(self) -> list[float]:
        count = int((self.bed_end - self.bed_start) // self.peg_pitch)
        return [self.peg_pitch * i for i in range(1, count + 1)
                if self.peg_pitch * i <= self.bed_end - 5]

    @property
    def platform_z(self) -> float:
        """Underside of the press tool's platform with the string held down."""
        return self.bed_thickness + self.string_diameter + self.blade_height

    @property
    def nut_rod_z(self) -> float:
        return self.string_underside(0) - self.rod_diameter / 2

    @property
    def bridge_rod_z(self) -> float:
        return self.string_underside(self.scale) - self.rod_diameter / 2

    @property
    def anchor_x(self) -> float:
        """Face of the anchor wall that the ball end pulls against."""
        return self.scale + self.afterlength

    @property
    def cheek_outer_y(self) -> float:
        return self.tuner_reach
