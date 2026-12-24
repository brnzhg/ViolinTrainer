"""Simplified purchased parts, for checking fits and clearances in the rig frame."""

from build123d import (
    Align, Box, BuildLine, BuildPart, BuildSketch, Circle, Color, Cone, Cylinder, Location,
    Locations, Mode, Part, Plane, Polyline, Pos, Sphere, Transition, add, sweep,
)

from violin_trainer.rig.params import RigParameters
from violin_trainer.rig.parts import strip_path

ON_FLOOR = (Align.CENTER, Align.CENTER, Align.MIN)
FROM_START = (Align.MIN, Align.CENTER, Align.MIN)
METAL = Color(0.72, 0.74, 0.77)
BRASS = Color(0.85, 0.68, 0.30)
COPPER = Color(0.80, 0.45, 0.28)


def extrusion(p: RigParameters) -> Part:
    with BuildPart() as part:
        with Locations((p.extrusion_start, 0, -p.extrusion_height)):
            Box(p.extrusion_length, p.extrusion_width, p.extrusion_height, align=FROM_START)
        for y in (-p.slot_offset, p.slot_offset):
            with Locations((p.extrusion_start, y, -6)):
                Box(p.extrusion_length, 6.2, 6, align=FROM_START, mode=Mode.SUBTRACT)
    return _labeled(part, "extrusion", METAL)


def string(p: RigParameters) -> Part:
    """Open string from the underside of the tuner post to the ball end."""
    radius = p.string_diameter / 2
    path = [
        (p.tuner_x, 0, p.tuner_z - p.tuner_post_diameter / 2 - radius),
        (0, 0, p.string_underside(0) + radius),
        (p.scale, 0, p.string_underside(p.scale) + radius),
        (p.anchor_x + p.anchor_thickness - 1.5, 0, p.anchor_height),
    ]
    with BuildPart() as part:
        with BuildLine() as line:
            Polyline(*path)
        with BuildSketch(Plane(path[0], z_dir=line.line % 0)):
            Circle(radius)
        sweep(path=line.line, transition=Transition.RIGHT)
        with Locations(path[-1]):
            Sphere(1.4)
    return _labeled(part, "string", Color(0.25, 0.25, 0.28))


def contact_rods(p: RigParameters) -> list[Part]:
    rods = []
    for name, x, z in (("nut", 0.0, p.nut_rod_z), ("bridge", p.scale, p.bridge_rod_z)):
        with BuildPart() as part:
            with Locations((x, 0, z)):
                Cylinder(p.rod_diameter / 2, 20, rotation=(90, 0, 0))
        rods.append(_labeled(part, f"{name} rod", BRASS))
    return rods


def tuner(p: RigParameters) -> Part:
    """Sealed guitar tuner: housing outside the cheek, post reaching past the string."""
    with BuildPart() as part:
        with Locations((p.tuner_x, p.cheek_outer_y, p.tuner_z)):
            Box(16, 11, 22, align=(Align.CENTER, Align.MIN, Align.CENTER))
        with Locations((p.tuner_x, p.cheek_outer_y + 1, p.tuner_z)):
            Cylinder(p.tuner_post_diameter / 2, p.tuner_reach + 6, rotation=(90, 0, 0),
                     align=ON_FLOOR)
            Cylinder(5, p.cheek_thickness + 1, rotation=(90, 0, 0), align=ON_FLOOR)
    return _labeled(part, "tuner", METAL)


def piezo(p: RigParameters) -> Part:
    with BuildPart() as part:
        with Locations((p.scale, 0, p.base_thickness)):
            Cylinder(p.piezo_diameter / 2, p.piezo_thickness, align=ON_FLOOR)
    return _labeled(part, "piezo", BRASS)


def magnets(p: RigParameters) -> list[Part]:
    offset = p.magnet_gap / 2 + p.magnet_web + (p.magnet[1] + p.magnet_clearance) / 2
    z = p.string_underside(p.magnet_x) + p.string_diameter / 2
    result = []
    for side in (-1, 1):
        with BuildPart() as part:
            with Locations((p.magnet_x, side * offset, z)):
                Box(*p.magnet)
        result.append(_labeled(part, "magnet", Color(0.35, 0.37, 0.42)))
    return result


def press_pins(p: RigParameters, position: float) -> list[Part]:
    pins = []
    for side in (-1, 1):
        with BuildPart() as part:
            with Locations((position, side * p.peg_offset, p.platform_z + p.peg_socket)):
                Cylinder(p.peg_diameter / 2, p.peg_length,
                         align=(Align.CENTER, Align.CENTER, Align.MAX))
        pins.append(_labeled(part, "press pin", METAL))
    return pins


def strip(p: RigParameters) -> Part:
    """Sensing strip in its groove, stopping short of the extrusion, which conducts."""
    with BuildPart() as part:
        add(strip_path(p, p.strip_width - 0.4))
        with Locations((p.extrusion_start, 0, 0)):
            Box(p.extrusion_length, p.extrusion_width, 1.2, align=FROM_START, mode=Mode.SUBTRACT)
        with Locations((p.bed_start, 0, p.terminal_height), (p.bed_end, 0, p.terminal_height)):
            Cylinder(1.6, 2, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
    return _labeled(part, "strip", Color(0.45, 0.27, 0.16))


def strip_terminals(p: RigParameters) -> list[Part]:
    """At each end of the bed, from inside out: insert, ring terminal and M3x6 screw."""
    result = []
    for x, turn in ((p.bed_start, -90), (p.bed_end, 90)):
        frame = Location((x, 0, p.terminal_height), (0, turn, 0))
        for label, color, solids in (
            ("insert", BRASS, _tube(p.m3_insert_hole / 2, 1.5, -5.7, -0.3)),
            ("ring terminal", COPPER, _tube(3, 1.6, 0, 0.8)),
            ("M3 screw", METAL, _tube(2.75, 0, 0.8, 2.8) + _tube(1.5, 0, -5.2, 0.8)),
        ):
            part = Part() + solids.moved(frame)
            part.label, part.color = label, color
            result.append(part)
    return result


def mounting_screws(p: RigParameters) -> list[Part]:
    """M5x8 button heads through the bases, M5x16 countersunk through the bed, and T-nuts."""
    flange = p.magnet_x - (p.magnet[0] + 2) / 2 - p.magnet_flange / 2
    button = _tube(p.m5_button_head / 2, 0, 0, 2.75) + _tube(2.5, 0, -8, 0)
    countersunk = Pos(0, 0, -1.25) * Cone(2.5, 5, 2.5) + _tube(2.5, 0, -16, -2.5)
    nut = Pos(0, 0, -3.75) * Box(10, 6, 3.5) - _tube(2.5, 0, -6, 0)
    result = []
    for positions, screw, z in (
        ((*p.head_screws, *p.tail_screws, flange), button, p.base_thickness),
        (p.bed_screws, countersunk, p.bed_thickness),
    ):
        for x in positions:
            for side in (-1, 1):
                for label, shape, height in (("M5 screw", screw, z), ("T-nut", nut, 0.0)):
                    part = Part() + shape.moved(Pos(x, side * p.slot_offset, height))
                    part.label, part.color = label, METAL
                    result.append(part)
    return result


def _tube(outer: float, inner: float, start: float, end: float) -> Part:
    """Cylinder along z between two heights, hollow if ``inner`` is given."""
    middle = Pos(0, 0, (start + end) / 2)
    solid = middle * Cylinder(outer, end - start)
    result: Part = solid - middle * Cylinder(inner, end - start) if inner else solid
    return result


def _labeled(builder: BuildPart, label: str, color: Color) -> Part:
    part = builder.part
    assert part is not None
    part.label = label
    part.color = color
    return part
