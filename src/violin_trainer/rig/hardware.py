"""Simplified purchased parts, for checking fits and clearances in the rig frame."""

from build123d import (
    Align, Box, BuildLine, BuildPart, BuildSketch, Circle, Color, Cylinder, Locations, Mode, Part,
    Plane, Polyline, Sphere, Transition, sweep,
)

from violin_trainer.rig.params import RigParameters

ON_FLOOR = (Align.CENTER, Align.CENTER, Align.MIN)
FROM_START = (Align.MIN, Align.CENTER, Align.MIN)
METAL = Color(0.72, 0.74, 0.77)
BRASS = Color(0.85, 0.68, 0.30)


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


def screw_heads(p: RigParameters) -> list[Part]:
    """M5 button heads on the bases and M3 heads on the bed's strip terminals."""
    flange = p.magnet_x - (p.magnet[0] + 2) / 2 - p.magnet_flange / 2
    heads = []
    for x in (*p.head_screws, *p.tail_screws, flange):
        for side in (-1, 1):
            with BuildPart() as part:
                with Locations((x, side * p.slot_offset, p.base_thickness)):
                    Cylinder(p.m5_button_head / 2, 2.75, align=ON_FLOOR)
            heads.append(_labeled(part, "M5 head", METAL))
    # Ring terminal plus pan head.
    for x, direction in ((p.bed_start, -1), (p.bed_end, 1)):
        with BuildPart() as part:
            with Locations((x + direction * 1.5, 0, p.terminal_height)):
                Cylinder(3, 3, rotation=(0, 90, 0))
        heads.append(_labeled(part, "strip terminal", METAL))
    return heads


def _labeled(builder: BuildPart, label: str, color: Color) -> Part:
    part = builder.part
    assert part is not None
    part.label = label
    part.color = color
    return part
