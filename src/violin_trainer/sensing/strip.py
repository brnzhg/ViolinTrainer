"""Finger position from the resistive strip."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from violin_trainer.rig.params import RigParameters

# With nothing touching, no current flows and the driven end sits at the supply.
TOUCH_LEVEL = 0.97
# A longer contact than one fingertip makes means several fingers, in fractions of
# the strip. Their own widths cannot be told apart, so a typical one is assumed.
ONE_FINGER = 0.06
TYPICAL_SPREAD = 0.008
SMOOTHING = 13  # frames, 20 ms


@dataclass(frozen=True)
class Contact:
    """Contact edges per frame, as fractions of the strip measured from the bridge end.

    NaN where nothing touches. The edges differ by the width of the contact, or
    by the distance between the outer fingers when several hold the string.
    """

    bridge_edge: np.ndarray
    nut_edge: np.ndarray


def _currents(strip: np.ndarray) -> np.ndarray:
    """Current in each drive phase, times the series resistor."""
    driven = np.stack([strip[:, 0, 0], strip[:, 1, 1], strip[:, 2, 0]], axis=1)
    currents: np.ndarray = np.maximum(1 - driven, 1e-6)
    return currents


def total_ratio(strip: np.ndarray) -> float:
    """End-to-end resistance over the series resistor, from frames with nothing touching."""
    untouched = strip[strip[:, 0, 0] > TOUCH_LEVEL]
    if len(untouched) < 20:
        raise ValueError("Lift every finger off the string to measure the strip's resistance")
    drop = untouched[:, 2, 0] - untouched[:, 2, 1]
    return float(np.median(drop / _currents(untouched)[:, 2]))


def locate(strip: np.ndarray, total: float) -> Contact:
    """Find both contact edges, allowing for current spreading along the contact.

    A fingertip presses several millimeters of string onto the strip through some
    contact resistance, so current from either end runs on past the contact's
    edge before leaving through the string. Treating the contact as a uniform
    leaky line of electrical length ``theta`` and characteristic resistance ``r0``,
    each direction reads its edge too far away by ``r0 tanh(theta / 2)``. The
    unpowered end reads ``r0 / sinh(theta)``, and what both directions leave
    unaccounted for is ``r0 (theta - 2 tanh(theta / 2))``: enough to solve for both.
    """
    current = _currents(strip)
    touching = (strip[:, 0, 0] < TOUCH_LEVEL) & (strip[:, 1, 1] < TOUCH_LEVEL)
    from_bridge = (strip[:, 0, 0] - strip[:, 0, 1]) / current[:, 0]
    from_nut = (strip[:, 1, 1] - strip[:, 1, 0]) / current[:, 1]
    through = (strip[:, 0, 1] / current[:, 0] + strip[:, 1, 0] / current[:, 1]) / 2
    readings = np.stack([from_bridge, from_nut, through], axis=1) / total
    readings = _smoothed(np.where(touching[:, None], readings, np.nan))
    readings[~touching] = np.nan

    bridge, nut, through = readings.T
    hidden = np.maximum(1 - bridge - nut, 1e-9)
    through = np.maximum(through, 1e-9)
    theta = np.interp(np.log(hidden / through), _LOG_HIDDEN, _THETA)
    r0 = through * np.sinh(theta)
    spread = np.where(r0 * theta < ONE_FINGER, r0 * np.tanh(theta / 2), TYPICAL_SPREAD)
    return Contact(bridge - spread, 1 - (nut - spread))


_THETA = np.geomspace(0.02, 15, 2000)
_LOG_HIDDEN = np.log(np.sinh(_THETA) * (_THETA - 2 * np.tanh(_THETA / 2)))


def _smoothed(values: np.ndarray) -> np.ndarray:
    """Centered moving average over the frames that have a value."""
    valid = ~np.isnan(values)
    kernel = np.ones(min(SMOOTHING, len(values)))
    result = np.empty_like(values)
    for column in range(values.shape[1]):
        sums = np.convolve(np.where(valid[:, column], values[:, column], 0), kernel, "same")
        counts = np.convolve(valid[:, column].astype(float), kernel, "same")
        result[:, column] = sums / np.maximum(counts, 1)
    return result


@dataclass(frozen=True)
class Calibration:
    """Maps a strip fraction to millimeters from the nut, through measured points."""

    total: float
    fractions: tuple[float, ...]   # increasing
    positions: tuple[float, ...]

    def position(self, fraction: np.ndarray) -> np.ndarray:
        """Linear between points, and continuing the end segments beyond them."""
        x, y = np.array(self.fractions), np.array(self.positions)
        segment = np.clip(np.searchsorted(x, fraction) - 1, 0, len(x) - 2)
        slope = (y[segment + 1] - y[segment]) / (x[segment + 1] - x[segment])
        result: np.ndarray = y[segment] + slope * (fraction - x[segment])
        return result

    @classmethod
    def nominal(cls, total: float, p: RigParameters) -> "Calibration":
        """Uniform strip between the two terminals, ignoring the rounded corners."""
        fold = p.bed_thickness - p.terminal_height
        length = p.bed_end - p.bed_start + 2 * fold
        return cls(total, (fold / length, 1 - fold / length), (p.bed_end, p.bed_start))

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.__dict__, indent=2) + "\n")

    @classmethod
    def load(cls, path: Path) -> "Calibration":
        data = json.loads(path.read_text())
        return cls(data["total"], tuple(data["fractions"]), tuple(data["positions"]))
