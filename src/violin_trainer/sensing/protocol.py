"""Raw frames from the rig's firmware, defined in ``firmware/rig/src/frame.h``."""

import binascii
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SYNC = b"\xa5\x5a"
PIEZO_RATE = 20_000.0
TICKS_PER_FRAME = 30
READS_PER_PHASE = 4
ADC_MAX = 4095
FRAME = np.dtype([
    ("sync", "u1", 2), ("sequence", "<u4"), ("strip", "<u2", (3, 2)),
    ("piezo", "<u2", TICKS_PER_FRAME), ("crc", "<u2"),
])


@dataclass(frozen=True)
class Recording:
    """Consecutive frames, with what was being played when they were taken."""

    frames: np.ndarray
    position: float | None = None  # press tool's hole, mm from the nut, if used
    note: str = ""

    @property
    def strip(self) -> np.ndarray:
        """Voltages as fractions of the supply: frames x phase x (bridge end, nut end)."""
        fractions: np.ndarray = self.frames["strip"] / (READS_PER_PHASE * ADC_MAX)
        return fractions

    @property
    def piezo(self) -> np.ndarray:
        samples: np.ndarray = self.frames["piezo"].reshape(-1) / ADC_MAX
        return samples

    @property
    def lost(self) -> int:
        """Frames missing from the middle, which would break the piezo's timing."""
        steps = np.diff(self.frames["sequence"].astype(np.int64))
        return int((steps - 1).sum())

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        position = np.nan if self.position is None else self.position
        np.savez_compressed(path, frames=self.frames, position=position, note=self.note)

    @classmethod
    def load(cls, path: Path) -> "Recording":
        with np.load(path) as data:
            position = float(data["position"])
            return cls(data["frames"], None if np.isnan(position) else position, str(data["note"]))


class FrameParser:
    """Finds valid frames in a byte stream, skipping partial or damaged ones."""

    def __init__(self) -> None:
        self._buffer = b""

    def feed(self, data: bytes) -> Iterator[np.void]:
        self._buffer += data
        size = FRAME.itemsize
        while (start := self._buffer.find(SYNC)) >= 0 and len(self._buffer) - start >= size:
            raw = self._buffer[start:start + size]
            if binascii.crc_hqx(raw[:-2], 0xFFFF) == int.from_bytes(raw[-2:], "little"):
                yield np.frombuffer(raw, FRAME)[0]
                self._buffer = self._buffer[start + size:]
            else:
                self._buffer = self._buffer[start + 1:]
