"""The assembled rig, with a check that nothing overlaps."""

from itertools import combinations

from build123d import Color, Part

from violin_trainer.rig import hardware, parts
from violin_trainer.rig.params import RigParameters

PRESS_AT = 110.0  # any of the bed's peg positions


def printed_parts(p: RigParameters, press_at: float = PRESS_AT) -> list[Part]:
    """Every printed part, in place in the rig frame."""
    built = [
        parts.head_block(p), parts.fingerboard_bed(p), parts.magnet_holder(p),
        parts.tail_block(p), parts.saddle(p), parts.press_tool(p, press_at),
    ]
    colors = [(0.30, 0.50, 0.70), (0.22, 0.24, 0.28), (0.70, 0.42, 0.36),
              (0.30, 0.50, 0.70), (0.86, 0.71, 0.50), (0.60, 0.78, 0.62)]
    for part, color in zip(built, colors, strict=True):
        part.color = Color(*color)
    return built


def purchased_parts(p: RigParameters, press_at: float = PRESS_AT) -> list[Part]:
    return [
        hardware.extrusion(p), hardware.string(p), *hardware.contact_rods(p), hardware.tuner(p),
        hardware.piezo(p), *hardware.magnets(p), hardware.strip(p), *hardware.strip_terminals(p), *hardware.mounting_screws(p),
        *hardware.press_pins(p, press_at),
    ]


def clashes(shapes: list[Part], tolerance: float = 0.05) -> list[tuple[str, str, float]]:
    """Pairs that overlap by more than ``tolerance`` mm³.

    The press tool and string are exempt: the string is modeled open, and the
    tool in the position where it holds the string down.
    """
    found = []
    boxes = [shape.bounding_box() for shape in shapes]
    for (a, box_a), (b, box_b) in combinations(zip(shapes, boxes, strict=True), 2):
        if {a.label, b.label} == {"press tool", "string"} or box_a.disjoint(box_b):
            continue
        overlap = a.intersect(b)
        solids = [] if overlap is None else overlap.solids()
        volume = sum(solid.volume for solid in solids)
        if volume > tolerance:
            found.append((a.label, b.label, volume))
    return found


if __name__ == "__main__":
    from ocp_vscode import show

    parameters = RigParameters()
    show(*printed_parts(parameters), *purchased_parts(parameters))
