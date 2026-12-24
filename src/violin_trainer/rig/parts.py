"""Printed parts of the single-string rig, modeled in the rig frame."""

from build123d import (
    Align, Axis, Box, BuildPart, CounterSinkHole, Cylinder, Locations, Mode, Part, add, chamfer,
    fillet,
)

from violin_trainer.rig.params import RigParameters

ON_FLOOR = (Align.CENTER, Align.CENTER, Align.MIN)
FROM_START = (Align.MIN, Align.CENTER, Align.MIN)
SLACK = 1.0  # Extra reach so cuts pass cleanly through a face.


def fingerboard_bed(p: RigParameters) -> Part:
    """Flat stand-in for a fingerboard, carrying one sensing strip under the string.

    The strip's groove runs over the rounded ends and down to an M3 clamp screw on
    each end face, so no terminal rises into the string's path. Peg holes along both
    edges locate the press tool. There is no crown or scoop: neither matters for
    one string moving by microns.
    """
    length = p.bed_end - p.bed_start
    with BuildPart() as bed:
        with Locations((p.bed_start, 0, 0)):
            Box(length, p.extrusion_width, p.bed_thickness, align=FROM_START)
        top = bed.edges().group_by(Axis.Z)[-1]
        fillet(top.filter_by(Axis.Y), p.bed_end_radius)
        chamfer(bed.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], 0.6)
        add(strip_path(p, p.strip_width), mode=Mode.SUBTRACT)
        with Locations(*((x, side * p.slot_offset, p.bed_thickness)
                         for x in p.bed_screws for side in (-1, 1))):
            CounterSinkHole(p.m5_clearance / 2, p.m5_countersink / 2, p.bed_thickness, 90)
        with Locations(*((x, side * p.peg_offset, p.bed_thickness)
                         for x in p.peg_positions for side in (-1, 1))):
            Cylinder((p.peg_diameter + p.peg_clearance) / 2, 2 * p.peg_hole_depth,
                     mode=Mode.SUBTRACT)
        with Locations((p.bed_start, 0, p.terminal_height), (p.bed_end, 0, p.terminal_height)):
            Cylinder(p.m3_insert_hole / 2, 2 * p.m3_insert_depth, rotation=(0, 90, 0),
                     mode=Mode.SUBTRACT)
    return _finished(bed, "bed")


def strip_path(p: RigParameters, width: float) -> Part:
    """Where the strip lies: one recess deep along the top, over the ends and down them."""
    length = p.bed_end - p.bed_start
    with BuildPart() as path:
        with Locations((p.bed_start, 0, 0)):
            Box(length, width, p.bed_thickness, align=FROM_START)
        fillet(path.edges().group_by(Axis.Z)[-1].filter_by(Axis.Y), p.bed_end_radius)
        with BuildPart(mode=Mode.SUBTRACT) as inside:
            with Locations((p.bed_start + p.strip_recess, 0, 0)):
                Box(length - 2 * p.strip_recess, 2 * width, p.bed_thickness - p.strip_recess,
                    align=FROM_START)
            fillet(inside.edges().group_by(Axis.Z)[-1].filter_by(Axis.Y),
                   p.bed_end_radius - p.strip_recess)
    return _finished(path, "strip path")


def head_block(p: RigParameters) -> Part:
    """Nut and tuner mount in one piece.

    The string crosses a brass rod, which is both the nut and the string's
    electrical contact. The front is hollowed for the bed's strip terminal, with
    a channel to one side for its wire.
    """
    front = 1.5
    nut_depth = 8.5
    cheek_top = p.tuner_z + p.tuner_hole / 2 + 5
    with BuildPart() as head:
        with Locations((p.head_start, 0, 0)):
            Box(front - p.head_start, p.extrusion_width, p.base_thickness, align=FROM_START)
        with Locations((front - nut_depth, 0, 0)):
            Box(nut_depth, 32, p.nut_rod_z, align=FROM_START)
        # Fins that keep the string centered just behind the rod.
        with Locations((front - nut_depth, 0, p.nut_rod_z)):
            Box(4.5, 12, 4, align=FROM_START)
            Box(4.5, p.string_slot, 4, align=FROM_START, mode=Mode.SUBTRACT)
        cheek_length = 2 * (p.tuner_x - p.head_start)
        with Locations((p.tuner_x, p.cheek_outer_y, 0)):
            Box(cheek_length, p.cheek_thickness, cheek_top, align=(Align.CENTER, Align.MAX, Align.MIN))
        with Locations((p.tuner_x, p.cheek_outer_y, p.tuner_z)):
            Cylinder(p.tuner_hole / 2, 4 * p.cheek_thickness, rotation=(90, 0, 0),
                     mode=Mode.SUBTRACT)
        with Locations((0, 0, p.nut_rod_z)):
            Cylinder(p.rod_diameter / 2, 26, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
        with Locations((front + SLACK, 0, 0)):
            Box(5 + SLACK, 12, 8.2, align=(Align.MAX, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((front + SLACK, 0, 2)):
            Box(3.5 + SLACK, 30, 4, align=(Align.MAX, Align.MAX, Align.MIN), mode=Mode.SUBTRACT)
        _base_screws(p, p.head_screws)
    return _finished(head, "head block")


def tail_block(p: RigParameters) -> Part:
    """Piezo pocket under the bridge, and the wall that holds the string's ball end.

    The disc lies brass side up on a flat floor, so the string's load only
    compresses it: bending would put its brittle ceramic in tension. A channel in
    the floor clears the solder joints and leads.
    """
    pocket_diameter = p.piezo_diameter + p.piezo_clearance
    pocket_end = 2 * p.scale - p.tail_start
    wall_end = p.anchor_x + p.anchor_thickness
    with BuildPart() as tail:
        with Locations((p.tail_start, 0, 0)):
            Box(wall_end - p.tail_start, p.extrusion_width, p.base_thickness, align=FROM_START)
            Box(pocket_end - p.tail_start, p.extrusion_width, p.pocket_wall_top, align=FROM_START)
        with Locations((p.scale, 0, p.base_thickness)):
            Cylinder(pocket_diameter / 2, p.bed_thickness, align=ON_FLOOR, mode=Mode.SUBTRACT)
        with Locations((p.scale, -4, p.base_thickness - 1.2)):
            Box(10, p.extrusion_width, 4, align=(Align.CENTER, Align.MAX, Align.MIN),
                mode=Mode.SUBTRACT)
        with Locations((p.anchor_x, 0, 0)):
            Box(p.anchor_thickness, 24, p.anchor_height + 6, align=FROM_START)
        with Locations((p.anchor_x - SLACK, 0, p.anchor_height - p.string_slot / 2)):
            Box(p.anchor_thickness + 2 * SLACK, p.string_slot, 20, align=FROM_START,
                mode=Mode.SUBTRACT)
        # Ball seat, open upward so the string drops in from above.
        with Locations((wall_end - 3, 0, p.anchor_height)):
            Cylinder(p.ball_diameter / 2, 3 + SLACK, rotation=(0, 90, 0),
                     align=ON_FLOOR, mode=Mode.SUBTRACT)
            Box(3 + SLACK, p.ball_diameter, 20, align=FROM_START, mode=Mode.SUBTRACT)
        _base_screws(p, p.tail_screws)
    return _finished(tail, "tail block")


def saddle(p: RigParameters) -> Part:
    """Bridge that floats on the piezo and carries the other contact rod."""
    bottom = p.base_thickness + p.piezo_thickness
    with BuildPart() as part:
        with Locations((p.scale, 0, bottom)):
            Cylinder(p.piezo_diameter / 2, 4, align=ON_FLOOR)
            Box(9, 22, p.bridge_rod_z - bottom, align=ON_FLOOR)
        with Locations((p.scale, 0, p.bridge_rod_z)):
            Cylinder(p.rod_diameter / 2, 40, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
    return _finished(part, "saddle")


def magnet_holder(p: RigParameters) -> Part:
    """Two magnets facing each other across the string, for the current-drive tests.

    Current along x in a field along y pushes the string along z, the direction
    the piezo senses. The magnets pull each other against the inner webs. The
    holder unbolts so it is out of the way for plucked tests.
    """
    size_x, size_y = (side + p.magnet_clearance for side in p.magnet[:2])
    string_z = p.string_underside(p.magnet_x) + p.string_diameter / 2
    slot_floor = string_z - p.magnet[2] / 2
    tower_x = p.magnet[0] + 2
    slot_y = p.magnet_gap / 2 + p.magnet_web + size_y / 2
    tower_y = 2 * (slot_y + size_y / 2 + 2.4)
    tower_start = p.magnet_x - tower_x / 2
    with BuildPart() as holder:
        with Locations((tower_start - p.magnet_flange, 0, 0)):
            Box(p.magnet_flange + tower_x, p.extrusion_width, p.base_thickness, align=FROM_START)
        with Locations((p.magnet_x, 0, 0)):
            Box(tower_x, tower_y, slot_floor + p.magnet[2], align=ON_FLOOR)
        with Locations((p.magnet_x, 0, string_z - p.magnet_gap / 2)):
            Box(2 * tower_x, p.magnet_gap, 40, align=ON_FLOOR, mode=Mode.SUBTRACT)
        with Locations((p.magnet_x, slot_y, slot_floor), (p.magnet_x, -slot_y, slot_floor)):
            Box(size_x, size_y, 40, align=ON_FLOOR, mode=Mode.SUBTRACT)
        _base_screws(p, (tower_start - p.magnet_flange / 2,))
    return _finished(holder, "magnet holder")


def press_tool(p: RigParameters, position: float) -> Part:
    """Blade that presses the string at a known place, guided by two dowel pins.

    The blade's bridge-side edge, which sets the pitch, lies on the pins' axis at
    x = ``position``. The pins only guide: the force on the string is whatever is
    pressed or stacked on the platform, so it can be repeated with a weight.
    """
    with BuildPart() as tool:
        with Locations((position, 0, p.platform_z)):
            Box(24, p.extrusion_width, p.peg_socket + 2, align=ON_FLOOR)
        with Locations((position, 0, p.platform_z - p.blade_height)):
            Box(6, 10, p.blade_height, align=(Align.MAX, Align.CENTER, Align.MIN))
        with Locations(*((position, side * p.peg_offset, p.platform_z) for side in (-1, 1))):
            Cylinder(p.peg_diameter / 2, p.peg_socket, align=ON_FLOOR, mode=Mode.SUBTRACT)
    return _finished(tool, "press tool")


def _base_screws(p: RigParameters, positions: tuple[float, ...]) -> None:
    """Cut M5 holes through the active part's base, over both extrusion slots."""
    with Locations(*((x, side * p.slot_offset, 0) for x in positions for side in (-1, 1))):
        Cylinder(p.m5_clearance / 2, 3 * p.base_thickness, mode=Mode.SUBTRACT)


def _finished(builder: BuildPart, label: str) -> Part:
    part = builder.part
    if part is None or len(part.solids()) != 1 or not part.is_valid:
        raise ValueError(f"The {label} did not build as one valid solid")
    part.label = label
    return part
