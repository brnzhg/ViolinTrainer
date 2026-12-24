"""Render the assembly guide's labeled pictures: ``uv run python scripts/draw_assembly.py [name ...]``."""

import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  Registers the render window backend.
from build123d import Align, Box, Part, Pos, Shape, Vector
from PIL import Image, ImageDraw, ImageFont
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkRenderingCore import (
    vtkLightKit, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter,
)

from render import _actor, _color, _outline, _surface
from violin_trainer.rig.assembly import printed_parts, purchased_parts
from violin_trainer.rig.params import RigParameters

OUTPUT = Path("docs/images")
SCALE = 2  # Drawn large, then reduced for smooth edges.
P = RigParameters()
Point = tuple[float, float, float]


@dataclass
class Label:
    text: str
    target: Point                 # in the rig frame, after any exploding
    at: tuple[float, float]       # label's center, as fractions of the picture from its top left


@dataclass
class Picture:
    parts: list[Part]
    toward_camera: Point
    center: Point
    height: float                 # mm shown from top to bottom
    size: tuple[int, int]
    labels: list[Label] = field(default_factory=list)


def rig(*names: str, press_at: float = 110.0) -> list[Part]:
    """Parts with these labels, or all of them except the press tool."""
    everything = [*printed_parts(P, press_at), *purchased_parts(P, press_at)]
    if names:
        missing = set(names) - {part.label for part in everything}
        assert not missing, missing
        return [part for part in everything if part.label in names]
    return [part for part in everything if part.label not in ("press tool", "press pin")]


def moved(parts: Iterable[Part], offsets: dict[str, Point]) -> list[Part]:
    result = []
    for part in parts:
        shifted = part.moved(Pos(*offsets.get(part.label, (0, 0, 0))))
        shifted.label, shifted.color = part.label, part.color
        result.append(shifted)
    return result


def cut(
    parts: Iterable[Part], keep: Iterable[str] = (), y: float = 0,
    step: tuple[float, float] | None = None,
) -> list[Part]:
    """Remove everything nearer the viewer than ``y``, except the parts named.

    ``step`` is an x before which the cut is made at a different y.
    """
    align = (Align.CENTER, Align.MIN, Align.CENTER)
    back = Pos(0, y, 0) * Box(2000, 500, 500, align=align)
    if step is not None:
        back = Pos(step[0] + 500, y, 0) * Box(1000, 500, 500, align=align) + (
            Pos(step[0] - 500, step[1], 0) * Box(1000, 500, 500, align=align))
    result = []
    for part in parts:
        if part.label in keep:
            result.append(part)
            continue
        remaining = part & back
        if remaining is not None and remaining.solids():
            section = Part(remaining.solids())
            section.label, section.color = part.label, part.color
            result.append(section)
    return result


def draw(picture: Picture, path: Path) -> None:
    width, height = (side * SCALE for side in picture.size)
    window = vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(width, height)
    window.SetMultiSamples(8)
    renderer = vtkRenderer()
    renderer.SetBackground(1, 1, 1)
    vtkLightKit().AddLightsToRenderer(renderer)
    window.AddRenderer(renderer)
    for part in picture.parts:
        shape: Shape = part
        color, _ = _color(shape, (0.7, 0.7, 0.7))
        surface = _surface(shape, 0.05)
        assert surface is not None
        renderer.AddActor(_actor(surface, color, 1))
        renderer.AddActor(_actor(_outline(shape), [0.35 * c for c in color], 1, line_width=2))
    direction, center = Vector(*picture.toward_camera).normalized(), Vector(*picture.center)
    camera = renderer.GetActiveCamera()
    camera.ParallelProjectionOn()
    camera.SetFocalPoint(*center)
    camera.SetPosition(*(center + direction * 1500))
    camera.SetViewUp(0, 0, 1)
    camera.SetParallelScale(picture.height / 2)
    renderer.ResetCameraClippingRange()
    window.Render()

    grab = vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.ReadFrontBufferOff()
    grab.Update()
    pixels = vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(height, width, -1)
    image = Image.fromarray(pixels[::-1, :, :3].copy())
    canvas = ImageDraw.Draw(image)
    font = ImageFont.load_default(15 * SCALE)
    placed = []
    for label in picture.labels:
        renderer.SetWorldPoint(*label.target, 1)
        renderer.WorldToDisplay()
        x, y, _ = renderer.GetDisplayPoint()
        target = (x, height - y)
        assert 0 <= x <= width and 0 <= y <= height, f"{label.text!r} points outside {path.name}"
        text_center = (label.at[0] * width, label.at[1] * height)
        canvas.line([text_center, target], fill="white", width=4 * SCALE)
        canvas.line([text_center, target], fill="#333333", width=round(1.5 * SCALE))
        radius = 3.2 * SCALE
        canvas.ellipse([target[0] - radius, target[1] - radius, target[0] + radius, target[1] + radius],
                       fill="white", outline="#333333", width=round(1.3 * SCALE))
        placed.append((label.text, text_center))
    for text, text_center in placed:
        box = canvas.multiline_textbbox(text_center, text, font=font, anchor="mm", align="center")
        pad = 6 * SCALE
        canvas.rounded_rectangle([box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad],
                                 radius=5 * SCALE, fill="#fffdf5", outline="#999999", width=SCALE)
        canvas.multiline_text(text_center, text, fill="#1c1c1c", font=font, anchor="mm", align="center")
    window.Finalize()
    path.parent.mkdir(parents=True, exist_ok=True)
    image.resize(picture.size, Image.Resampling.LANCZOS).save(path, optimize=True)
    print(f"Wrote {path}")


def overview() -> Picture:
    return Picture(
        [*rig(), *rig("press tool", "press pin")], (0.55, -1, 0.75), (180, 0, 0), 250, (1500, 640),
        [
            Label("tuner", (P.tuner_x, 30, P.tuner_z + 11), (0.10, 0.10)),
            Label("head block", (-58, -10, 4), (0.06, 0.36)),
            Label("nut rod", (0, -8, P.nut_rod_z + 1.5), (0.27, 0.10)),
            Label("press tool", (115, -5, 30), (0.42, 0.10)),
            Label("bed", (60, -20, 7), (0.22, 0.72)),
            Label("strip", (170, 0, 12), (0.56, 0.16)),
            Label("string", (225, 0, P.string_underside(225) + 0.7), (0.66, 0.22)),
            Label("magnet holder\n(drive test only)", (292, -12, 14), (0.60, 0.90)),
            Label("saddle on the piezo", (P.scale, 0, 14), (0.84, 0.30)),
            Label("tail block", (340, -20, 6), (0.77, 0.92)),
            Label("2040 extrusion", (100, -20, -10), (0.35, 0.86)),
        ],
    )


def exploded() -> Picture:
    lift = {
        "bed": 45.0, "strip": 80.0, "insert": 45.0, "ring terminal": 45.0, "M3 screw": 45.0,
        "head block": 30.0, "tuner": 30.0, "nut rod": 55.0, "tail block": 30.0, "piezo": 50.0,
        "saddle": 65.0, "bridge rod": 82.0, "magnet holder": 30.0, "magnet": 62.0, "string": 120.0,
        "M5 screw": 105.0, "T-nut": 14.0,
    }
    offsets: dict[str, Point] = {name: (0, 0, z) for name, z in lift.items()}
    offsets["tuner"] = (0, 25, 30)
    parts = []
    for part in rig():
        x = part.center().X
        shift = dict(offsets)
        # Terminals pull out along the bed; base screws sit lower than the bed's.
        if part.label in ("ring terminal", "M3 screw", "insert"):
            step = {"insert": 6, "ring terminal": 12, "M3 screw": 17}[part.label]
            shift[part.label] = (-step if x < 100 else step, 0, 45)
        if part.label == "M5 screw" and not 0 < x < P.bed_end:
            shift[part.label] = (0, 0, 52)
        parts += moved([part], shift)
    return Picture(parts, (0.55, -1, 0.75), (180, 0, 48), 330, (1500, 850), [
        Label("string", (150, 0, 120 + P.string_underside(150)), (0.45, 0.07)),
        Label("M5x16 countersunk, 8", (95, -10, 116), (0.24, 0.10)),
        Label("strip", (60, 0, 92), (0.13, 0.20)),
        Label("nut rod", (0, -8, 66), (0.06, 0.30)),
        Label("tuner", (P.tuner_x, 60, 50), (0.05, 0.12)),
        Label("head block", (-50, -20, 32), (0.05, 0.62)),
        Label("insert, ring terminal,\nM3x6 screw (both ends)", (286, 0, 49.5), (0.56, 0.93)),
        Label("M5x8 button head, 10", (353, -10, 58), (0.92, 0.88)),
        Label("bed", (200, -20, 50), (0.40, 0.72)),
        Label("magnets", (299, 8, 82), (0.66, 0.20)),
        Label("bridge rod", (P.scale, 5, 97), (0.78, 0.15)),
        Label("saddle", (P.scale + 5, -8, 75), (0.88, 0.27)),
        Label("piezo", (P.scale + 9, -8, 54), (0.93, 0.40)),
        Label("tail block", (388, -8, 38), (0.95, 0.60)),
        Label("T-nut, 18", (25, -10, 14), (0.12, 0.82)),
        Label("2040 extrusion", (120, -20, -10), (0.30, 0.93)),
    ])


def strip_end() -> Picture:
    parts = cut(rig("head block", "bed", "strip", "insert", "ring terminal", "M3 screw", "nut rod",
                    "extrusion", "string"), keep=("string", "M3 screw", "insert"))
    return Picture(parts, (0.12, -1, 0.22), (3, 0, 7), 32, (1100, 620), [
        Label("string", (15, 0, P.string_underside(15) + 0.4), (0.82, 0.10)),
        Label("strip folds over\nthe rounded end", (2.5, 0, 11.6), (0.56, 0.10)),
        Label("nut rod", (0, -9, P.nut_rod_z + 1), (0.33, 0.10)),
        Label("fins keep the\nstring centered", (-5, -5, 14), (0.12, 0.16)),
        Label("M3x6 screw", (-0.2, -2, 4), (0.12, 0.60)),
        Label("ring terminal\nagainst the strip", (1.5, 0, 6.8), (0.14, 0.82)),
        Label("heat-set insert", (5, -1.9, 4.5), (0.62, 0.80)),
        Label("bed", (18, 0, 6), (0.86, 0.55)),
        Label("extrusion: keep the\nterminal clear of it", (3, 0, -2.5), (0.42, 0.93)),
    ])


def bridge() -> Picture:
    names = ("tail block", "saddle", "bridge rod", "piezo", "string", "extrusion", "M5 screw", "T-nut")
    # Cut nearer the viewer at the piezo, where its lead channel is.
    parts = cut(rig(*names), keep=("string", "bridge rod"), step=(346, -7))
    return Picture(parts, (-0.25, -1, 0.38), (352, 0, 5), 52, (1200, 600), [
        Label("bridge rod, glued in", (P.scale, -9, P.bridge_rod_z + 1.2), (0.28, 0.08)),
        Label("saddle, free to press\non the piezo", (P.scale - 3, -7, 11), (0.10, 0.20)),
        Label("piezo, brass side up", (P.scale - 9, -7, 4.25), (0.10, 0.66)),
        Label("channel for solder\njoints and leads", (P.scale + 1, -7, 3.4), (0.30, 0.90)),
        Label("string", (350, 0, 13.4), (0.52, 0.10)),
        Label("ball end drops into\nits seat from above", (P.anchor_x + 8.5, -1, P.anchor_height), (0.88, 0.14)),
        Label("tail block", (362, 0, 2), (0.66, 0.88)),
    ])


def head() -> Picture:
    parts = rig("head block", "tuner", "nut rod", "string", "bed", "strip", "extrusion", "M5 screw")
    return Picture(parts, (0.75, -1, 0.85), (-22, 4, 6), 78, (1100, 680), [
        Label("string leaves the\nunderside of the post", (P.tuner_x, 0, P.tuner_z - 3), (0.14, 0.86)),
        Label("tuner clamped\nthrough the cheek", (P.tuner_x, 30, 20), (0.15, 0.10)),
        Label("string passes\nbetween the fins", (-5, 0, 13), (0.55, 0.10)),
        Label("and over the nut rod", (0, 2, 12.4), (0.78, 0.17)),
        Label("solder the ground\nwire to one end", (0, -10, P.nut_rod_z), (0.44, 0.92)),
        Label("terminal wire exits here", (0, -19, 5), (0.76, 0.93)),
    ])


def press() -> Picture:
    x = 110.0
    parts = cut([*rig("bed", "strip", "extrusion"), *rig("press tool", "press pin", press_at=x)],
                y=-P.peg_offset, keep=("press pin",))
    return Picture(parts, (0.45, -1, 0.42), (x, -10, 14), 58, (1100, 620), [
        Label("press or stack\na weight here", (x, -5, P.platform_z + 7), (0.50, 0.08)),
        Label("this edge sets the pitch,\nin line with the pins", (x, -3, 14), (0.84, 0.28)),
        Label("pins only guide", (x, -P.peg_offset - 2, 18), (0.15, 0.30)),
        Label("guide holes,\n10 mm apart", (x + 20, -P.peg_offset, 10), (0.85, 0.72)),
        Label("strip", (x - 25, 0, 12), (0.12, 0.60)),
    ])


PICTURES: dict[str, Callable[[], Picture]] = {
    "overview": overview, "exploded": exploded, "strip-end": strip_end, "bridge": bridge,
    "head": head, "press-tool": press,
}

if __name__ == "__main__":
    for name in sys.argv[1:] or PICTURES:
        draw(PICTURES[name](), OUTPUT / f"{name}.png")
