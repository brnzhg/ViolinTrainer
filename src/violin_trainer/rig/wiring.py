"""Breadboard layout of the rig's electronics, as data.

``scripts/draw_wiring.py`` draws it and ``tests/test_wiring.py`` traces it against
the intended circuit, so the picture in the guide is known to be electrically right.

Holes are named as on an 830-point board: ``c28`` is row c, column 28. Rail holes are
``T+``, ``T-``, ``B+`` or ``B-`` (top or bottom) and a column. The Teensy's USB
socket is at column 1, with pin 0 on the bottom side.
"""

import re
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Component:
    name: str
    leads: dict[str, str]   # terminal: hole
    value: str = ""


@dataclass(frozen=True)
class Wire:
    start: str
    end: str
    color: str
    # Corners for drawing, as (column, row), rows counted down from j = 0 to a = 11.
    via: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class RigLead:
    """A wire coming from the rig."""

    name: str
    hole: str
    color: str


# From PJRC's card and Microchip's datasheet, left to right as placed on the board.
TEENSY_TOP = ["Vin", "GND", "3.3V", *(str(pin) for pin in range(23, 12, -1)), "GND",
              *(str(pin) for pin in range(41, 32, -1))]
TEENSY_BOTTOM = ["GND", *(str(pin) for pin in range(13)), "3.3V",
                 *(str(pin) for pin in range(24, 33))]
CHIP_COLUMN = 32
CHIP_BOTTOM = ["OUTA", "INA-", "INA+", "VDD", "INB+", "INB-", "OUTB"]
CHIP_TOP = ["OUTD", "IND-", "IND+", "VSS", "INC+", "INC-", "OUTC"]


def _teensy() -> dict[str, str]:
    leads = {}
    for row, pins in (("g", TEENSY_TOP), ("c", TEENSY_BOTTOM)):
        for column, pin in enumerate(pins, 1):
            # Several pins are ground or 3.3 V; tell them apart by hole.
            leads[f"{pin}@{row}{column}" if pin in ("GND", "3.3V") else pin] = f"{row}{column}"
    return leads


TEENSY = Component("Teensy", _teensy())
CHIP = Component("MCP6004", {
    pin: f"{row}{CHIP_COLUMN + i}"
    for row, pins in (("f", CHIP_TOP), ("e", CHIP_BOTTOM)) for i, pin in enumerate(pins)
})
RESISTORS = [
    Component("R1", {"1": "c28", "2": "c34"}, "match strip"),
    Component("R2", {"1": "c42", "2": "c36"}, "match strip"),
    Component("R3", {"1": "h52", "2": "h46"}, "1 MΩ"),
    Component("R4", {"1": "g46", "2": "g40"}, "1 MΩ"),
]
DIODES = [  # The cathode is the banded end.
    Component("D1", {"anode": "f46", "cathode": "f52"}, "1N4148"),
    Component("D2", {"anode": "i40", "cathode": "i46"}, "1N4148"),
]
CAPACITOR = Component("C1", {"1": "d35", "2": "g35"}, "100 nF")
COMPONENTS = [TEENSY, CHIP, *RESISTORS, *DIODES, CAPACITOR]

RED, BLACK = "#d62f2f", "#222222"
BRIDGE, NUT, PIEZO = "#2f6fd0", "#2a9a55", "#d9822b"
WIRES = [
    Wire("j3", "T+3", RED), Wire("j2", "T-2", BLACK),
    Wire("a15", "B+15", RED), Wire("a1", "B-1", BLACK),
    # Drive pins to the series resistors.
    Wire("b4", "b28", BRIDGE), Wire("a5", "a42", NUT, ((5, 11.7), (42, 11.7))),
    # Follower outputs to the analog pins.
    Wire("b32", "h13", BRIDGE, ((30, 10), (30, 2))),
    Wire("a38", "i12", NUT, ((38, 12.3), (29, 12.3), (29, 1))),
    Wire("j38", "j11", PIEZO, ((38, -0.7), (11, -0.7))),
    # Outputs tied to the inverting inputs, and the unused amplifier parked.
    Wire("d32", "d33", BRIDGE), Wire("d37", "d38", NUT), Wire("g37", "g38", PIEZO),
    Wire("g32", "g33", "#888888"), Wire("h34", "T-34", BLACK),
    # Power for the chip and the piezo's bias.
    Wire("b35", "B+35", RED), Wire("h35", "T-35", BLACK),
    Wire("j52", "T+52", RED), Wire("j40", "T-40", BLACK),
    Wire("h36", "j46", PIEZO, ((39, 2), (39, -1.3), (46, -1.3))),
]
RIG_LEADS = [
    RigLead("string (nut rod)", "B-26", BLACK),
    RigLead("strip, bridge end", "a34", BRIDGE),
    RigLead("strip, nut end", "a36", NUT),
    RigLead("piezo, ceramic", "i36", PIEZO),
    RigLead("piezo, brass", "T-26", BLACK),
]


def holes() -> list[str]:
    """Every occupied hole, once per lead in it."""
    return [
        *(hole for part in COMPONENTS for hole in part.leads.values()),
        *(hole for wire in WIRES for hole in (wire.start, wire.end)),
        *(lead.hole for lead in RIG_LEADS),
    ]


def strip_of(hole: str) -> str:
    """The group of holes that the breadboard itself connects."""
    match = re.fullmatch(r"([a-j])(\d+)|([TB][+-])\d+", hole)
    if match is None or (match[2] and not 1 <= int(match[2]) <= 63):
        raise ValueError(f"No such hole: {hole}")
    if match[3]:
        return match[3]
    return f"{match[2]}{'bottom' if match[1] <= 'e' else 'top'}"


def nets() -> set[frozenset[str]]:
    """Terminals joined by the board, the wires and the Teensy's shared power pins."""
    parent: dict[str, str] = {}

    def root(node: str) -> str:
        while parent.setdefault(node, node) != node:
            node = parent[node]
        return node

    for wire in WIRES:
        parent[root(strip_of(wire.start))] = root(strip_of(wire.end))
    for power in ("GND", "3.3V"):
        pins = [hole for pin, hole in TEENSY.leads.items() if pin.startswith(power)]
        for hole in pins[1:]:
            parent[root(strip_of(hole))] = root(strip_of(pins[0]))

    groups: dict[str, set[str]] = defaultdict(set)
    for part in COMPONENTS:
        for terminal, hole in part.leads.items():
            groups[root(strip_of(hole))].add(f"{part.name} {terminal.split('@')[0]}")
    for lead in RIG_LEADS:
        groups[root(strip_of(lead.hole))].add(lead.name)
    return {frozenset(group) for group in groups.values()}
