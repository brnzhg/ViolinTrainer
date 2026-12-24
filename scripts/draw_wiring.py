"""Draw the wiring guide's schematic and breadboard: ``uv run python scripts/draw_wiring.py``."""

from pathlib import Path

from violin_trainer.rig import wiring as w

OUTPUT = Path("docs/images")
INK, FAINT = "#222222", "#8a8a8a"
TEENSY_GREEN, CHIP_GRAY = "#1f7a4d", "#3a3d44"
Point = tuple[float, float]


class Drawing:
    def __init__(self, width: float, height: float) -> None:
        self.width, self.height = width, height
        self.items: list[str] = []

    def rect(self, x: float, y: float, width: float, height: float, fill: str = "none",
             stroke: str = "none", radius: float = 0, line: float = 1.5) -> None:
        self.items.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}"'
                          f' rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{line}"/>')

    def circle(self, center: Point, radius: float, fill: str, stroke: str = "none") -> None:
        self.items.append(f'<circle cx="{center[0]:.1f}" cy="{center[1]:.1f}" r="{radius}"'
                          f' fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')

    def path(self, points: list[Point], color: str = INK, line: float = 2, *,
             closed: bool = False, fill: str = "none", dash: str = "") -> None:
        data = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points) + (" Z" if closed else "")
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{data}" fill="{fill}" stroke="{color}" stroke-width="{line}"'
                          f' stroke-linejoin="round" stroke-linecap="round"{dashes}/>')

    def text(self, x: float, y: float, text: str, size: float = 14, color: str = INK,
             anchor: str = "middle", bold: bool = False, turn: float = 0) -> None:
        weight = ' font-weight="bold"' if bold else ""
        turned = f' transform="rotate({turn} {x:.1f} {y:.1f})"' if turn else ""
        self.items.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}"'
                          f' text-anchor="{anchor}" dominant-baseline="central"{weight}{turned}>'
                          f"{text}</text>")

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}"'
            f' width="{self.width}" height="{self.height}" font-family="Helvetica, Arial, sans-serif">\n'
            '<rect width="100%" height="100%" fill="white"/>\n' + "\n".join(self.items) + "\n</svg>\n")
        print(f"Wrote {path}")

    # Circuit symbols.
    def ground(self, x: float, y: float) -> None:
        self.path([(x, y), (x, y + 12)])
        for i, half in enumerate((13, 8, 3)):
            self.path([(x - half, y + 12 + 6 * i), (x + half, y + 12 + 6 * i)])

    def supply(self, x: float, y: float) -> None:
        self.path([(x, y), (x, y - 12)], w.RED)
        self.path([(x - 12, y - 12), (x + 12, y - 12)], w.RED, 3)
        self.text(x, y - 24, "3.3 V", 13, w.RED)

    def resistor(self, x: float, top: float, bottom: float, label: str, side: int = 1) -> None:
        middle = (top + bottom) / 2
        zigzag = [(x + (8 if i % 2 else -8), middle - 20 + 40 * (i + 0.5) / 6) for i in range(6)]
        self.path([(x, top), (x, middle - 20), *zigzag, (x, middle + 20), (x, bottom)])
        self.text(x + 16 * side, middle, label, 13, anchor="start" if side > 0 else "end")

    def diode(self, x: float, top: float, bottom: float, label: str) -> None:
        """Pointing up: the banded cathode is at the top."""
        middle = (top + bottom) / 2
        self.path([(x, top), (x, bottom)])
        self.path([(x - 10, middle + 9), (x + 10, middle + 9), (x, middle - 9)], closed=True, fill=INK)
        self.path([(x - 10, middle - 9), (x + 10, middle - 9)], line=3)
        self.text(x + 16, middle, label, 13, anchor="start")

    def follower(self, x: float, y: float, color: str) -> Point:
        """Op-amp with its + input at (x, y) and output tied to -; returns the output."""
        out = (x + 62, y + 12)
        self.path([(x, y - 14), (x, y + 38), out], closed=True, fill="#eef0f3")
        self.text(x + 11, y, "+", 16)
        self.text(x + 11, y + 24, "−", 16)
        self.path([(x, y + 24), (x - 14, y + 24), (x - 14, y + 54), (out[0] + 12, y + 54),
                   (out[0] + 12, out[1])], color)
        self.circle((out[0] + 12, out[1]), 3.5, color)
        return out

    def pin(self, x: float, y: float, name: str) -> None:
        """Teensy pin whose left edge is at x."""
        self.rect(x, y - 14, 74, 28, TEENSY_GREEN, radius=5)
        self.text(x + 37, y, name, 14, "white", bold=True)


def schematic() -> Drawing:
    d = Drawing(1320, 800)
    d.text(30, 32, "Rig, from the side", 17, anchor="start", bold=True)
    nut, bridge, string_y = 150.0, 1010.0, 96.0
    # String, nut and bridge.
    d.path([(nut - 60, string_y + 24), (nut, string_y), (bridge, string_y - 14),
            (bridge + 90, string_y + 24)], line=3)
    for x, y in ((nut, string_y + 8), (bridge, string_y - 6)):
        d.circle((x, y), 7, "#d9ad4c", INK)
    d.text(nut, string_y - 24, "nut rod", 13)
    d.text(bridge, string_y - 40, "bridge rod", 13)
    d.text(400, string_y - 24, "string, grounded", 13)
    d.path([(nut - 60, string_y + 24), (nut - 90, string_y + 24)], dash="2 5")
    # Finger.
    d.path([(566, 58), (566, 90), (574, 101), (592, 101), (600, 90), (600, 58)], "#c98f6b", 2,
           fill="#f0c8a8")
    d.text(620, 66, "finger presses the string onto the strip", 13, "#a0653f", "start")
    # Strip, piezo.
    strip_y = string_y + 24
    d.rect(nut + 30, strip_y, 700, 12, "#6b4226", radius=3)
    d.text(400, strip_y + 28, "resistive strip", 13, "#6b4226")
    d.rect(bridge - 18, string_y + 4, 36, 24, "#e6cf9f", INK)
    d.rect(bridge - 46, string_y + 28, 92, 7, "#d9ad4c", INK)
    d.text(bridge + 62, string_y + 48, "piezo", 13, "#8a6a1f")
    # The string's ground wire, from the nut rod.
    d.path([(nut, string_y + 16), (nut, 220)])
    d.ground(nut, 220)

    d.rect(20, 270, 1280, 505, "#fafafa", "#d5d5d5", 10)
    d.text(40, 292, "Breadboard", 17, anchor="start", bold=True)

    for x, start, color, drive, sense, resistor, title in (
        (220.0, nut + 50, w.NUT, "pin 3", "A1", "R2", "Nut end"),
        (590.0, nut + 710, w.BRIDGE, "pin 2", "A0", "R1", "Bridge end"),
    ):
        node = 420.0
        d.path([(start, strip_y + 12), (start, 240), (x, 240), (x, node)], color, 2.5)
        d.text(x - 14, 340, title, 14, color, "end", bold=True)
        d.circle((x, node), 4, color)
        d.path([(x, node), (x + 70, node)], color, 2.5)
        out = d.follower(x + 70, node, color)
        d.path([out, (x + 190, out[1])], color, 2.5)
        d.pin(x + 190, out[1], sense)
        d.resistor(x, node, 590, f"{resistor}, near the strip's resistance")
        d.path([(x, 590), (x, 640), (x + 40, 640)], color, 2.5)
        d.pin(x + 40, 640, drive)

    # Piezo channel.
    x, node = 1010.0, 480.0
    d.path([(bridge - 20, string_y + 35), (bridge - 20, 240), (x, 240), (x, node)], w.PIEZO, 2.5)
    d.text(x - 14, 340, "Piezo", 14, w.PIEZO, "end", bold=True)
    d.path([(bridge + 30, string_y + 35), (bridge + 30, 190)])
    d.ground(bridge + 30, 190)
    d.path([(x - 60, node), (x + 150, node)], w.PIEZO, 2.5)
    for part_x in (x - 60, x + 80):
        d.circle((part_x, node), 4, w.PIEZO)
    d.circle((x, node), 4, w.PIEZO)
    d.supply(x - 60, 390)
    d.resistor(x - 60, 390, node, "R3 1 MΩ", -1)
    d.resistor(x - 60, node, 580, "R4 1 MΩ", -1)
    d.ground(x - 60, 580)
    d.supply(x + 80, 390)
    d.diode(x + 80, 390, node, "D1")
    d.diode(x + 80, node, 580, "D2")
    d.ground(x + 80, 580)
    out = d.follower(x + 150, node, w.PIEZO)
    d.path([out, (x + 226, out[1]), (x + 226, 620)], w.PIEZO, 2.5)
    d.pin(x + 189, 634, "A2")

    d.text(40, 720, "Triangles are three of the four op-amps in the MCP6004. Each copies the voltage at its + input, so"
           " the Teensy's inputs do not load the strip or the piezo.", 13, FAINT, "start")
    d.text(40, 742, "Not shown: the chip runs from 3.3 V and ground with C1 (100 nF) across it, and the fourth"
           " op-amp is parked with its + input grounded.", 13, FAINT, "start")
    return d


PITCH = 22.0
LEFT, TOP = 62.0, 190.0
RAILS = {"T+": -4.0, "T-": -3.0, "B+": 15.0, "B-": 14.0}


def row_y(row: float) -> float:
    return TOP + PITCH * row


def at(hole: str) -> Point:
    if hole[0] in "TB":
        return LEFT + PITCH * int(hole[2:]), row_y(RAILS[hole[:2]])
    row = "jihgf_edcba".index(hole[0]) + (1 if hole[0] <= "e" else 0)
    return LEFT + PITCH * int(hole[1:]), row_y(row)


def breadboard() -> Drawing:
    d = Drawing(LEFT * 2 + PITCH * 62, 660)
    left, right = LEFT + PITCH * 0.2, LEFT + PITCH * 63.8
    d.rect(left, row_y(-4.8), right - left, PITCH * 20.6, "#f7f5ef", "#c9c4b5", 8)
    d.rect(left, row_y(5) - 5, right - left, PITCH + 10 - PITCH * 0.4, "#e8e4d8")
    for rail, row in RAILS.items():
        color = w.RED if rail[1] == "+" else "#3a5fb0"
        offset = -0.55 if rail in ("T+", "B-") else 0.55
        d.path([(left + 12, row_y(row + offset)), (right - 12, row_y(row + offset))], color, 1.5)
        for end, x in (("start", left - 6), ("end", right + 6)):
            d.text(x, row_y(row), "+" if rail[1] == "+" else "−", 18, color,
                   "end" if end == "start" else "start", bold=True)
        for column in range(1, 64):
            d.circle(at(f"{rail}{column}"), 2.6, "#b9b4a6")
    for column in range(1, 64):
        for letter in "abcdefghij":
            d.circle(at(f"{letter}{column}"), 2.6, "#b9b4a6")
        if column == 1 or column % 5 == 0:
            for height in (-1.75, 12.85):
                d.text(at(f"a{column}")[0], row_y(height), str(column), 10, FAINT)
    for letter in "abcdefghij":
        for x in (left - 6, right + 6):
            d.text(x, at(f"{letter}1")[1], letter, 12, FAINT, "end" if x < left else "start")

    _teensy(d)
    x, y = at(f"f{w.CHIP_COLUMN}")
    bottom = at("e1")[1]
    d.rect(x - 9, y + 5, PITCH * 6 + 18, bottom - y - 10, CHIP_GRAY, radius=3)
    d.circle((x + 1, bottom - 13), 3, "#cfd2d8")
    d.path([(x - 9, (y + bottom) / 2 - 5), (x - 3, (y + bottom) / 2), (x - 9, (y + bottom) / 2 + 5)], "#cfd2d8", 1.5)
    d.text(x + PITCH * 4.6, (y + bottom) / 2, "MCP6004", 11, "white", bold=True)
    for hole in w.CHIP.leads.values():
        d.circle(at(hole), 4, "#c9ccd2", INK)

    for wire in w.WIRES:
        corners = [(LEFT + PITCH * across, row_y(down)) for across, down in wire.via]
        d.path([at(wire.start), *corners, at(wire.end)], "white", 6)
        d.path([at(wire.start), *corners, at(wire.end)], wire.color, 3.5)
        for hole in (wire.start, wire.end):
            d.circle(at(hole), 4, wire.color, "white")
    for part in w.RESISTORS:
        _axial(d, part, "#e3c594", None)
    for part in w.DIODES:
        _axial(d, part, "#e08a4a", part.leads["cathode"])
    (cx, top), (_, low) = at(w.CAPACITOR.leads["2"]), at(w.CAPACITOR.leads["1"])
    d.path([(cx, top), (cx, low)], "#777", 2.5)
    d.rect(cx - 8, (top + low) / 2 - 17, 16, 34, "#e9b94a", INK, 7, 1.2)
    d.text(cx, (top + low) / 2, "C1", 10, bold=True, turn=-90)
    for hole in w.CAPACITOR.leads.values():
        d.circle(at(hole), 3.5, "#777")

    for lead in w.RIG_LEADS:
        x, y = at(lead.hole)
        above = lead.hole[0] in "Ti"
        tip = 62.0 if above else 574.0 if lead.hole == "a34" else 600.0
        d.path([(x, y), (x, tip)], "white", 7)
        d.path([(x, y), (x, tip)], lead.color, 4)
        d.circle((x, y), 5, lead.color, "white")
        anchor, shift = ("end", -10) if lead.hole in ("a34", "T-26", "B-26") else ("start", 10)
        d.text(x + shift, tip + (-2 if above else 2), f"{lead.name} → {_plain(lead.hole)}", 14,
               lead.color, anchor, bold=True)
    d.text(LEFT + 4, 28, "Breadboard, from above. Thick labeled wires go to the rig. C1 stands over the chip.",
           15, anchor="start", bold=True)
    return d


def _plain(hole: str) -> str:
    return f"{'top' if hole[0] == 'T' else 'bottom'} − rail" if hole[0] in "TB" else hole


def _teensy(d: Drawing) -> None:
    (x, top), (end, bottom) = at("g1"), at("c24")
    d.rect(x - 11, top - 11, end - x + 22, bottom - top + 22, TEENSY_GREEN, "#14573a", 4)
    d.rect(x - 24, (top + bottom) / 2 - 18, 40, 36, "#c4c7cc", "#777", 3)
    d.text(x - 4, (top + bottom) / 2, "USB", 11, bold=True)
    d.text((x + end) / 2, (top + bottom) / 2, "Teensy 4.1", 17, "white", bold=True)
    analog = {"14": "A0", "15": "A1", "16": "A2"}
    wired = {w.strip_of(hole) for wire in w.WIRES for hole in (wire.start, wire.end)}
    for terminal, hole in w.TEENSY.leads.items():
        name = terminal.split("@")[0]
        px, py = at(hole)
        used = w.strip_of(hole) in wired
        d.circle((px, py), 4.5, "#f2c84b" if used else "#9fb8a9", "#14573a")
        inward = 19 if hole[0] == "g" else -19
        d.text(px, py + inward, analog.get(name, name), 10.5 if used else 8.5,
               "white" if used else "#a9cdb9", bold=used, turn=-90)


def _axial(d: Drawing, part: w.Component, fill: str, band: str | None) -> None:
    (x1, y), (x2, _) = sorted(at(hole) for hole in part.leads.values())
    d.path([(x1, y), (x2, y)], "#777", 2.5)
    for x in (x1, x2):
        d.circle((x, y), 3.5, "#777")
    middle = (x1 + x2) / 2
    d.rect(middle - 44, y - 8, 88, 16, fill, INK, 5, 1.2)
    if band is not None:
        side = 1 if at(band)[0] > middle else -1
        d.rect(middle + side * 34 - 3, y - 8, 6, 16, INK)
    d.text(middle - (0 if band is None else 4), y + 0.5, f"{part.name} {part.value}", 10.5, bold=True)


if __name__ == "__main__":
    schematic().save(OUTPUT / "schematic.svg")
    breadboard().save(OUTPUT / "breadboard.svg")
