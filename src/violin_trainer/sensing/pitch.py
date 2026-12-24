"""Pitch of plucked notes from the piezo."""

import math

import numpy as np

SETTLE = 0.03       # skip the pluck itself, seconds
WINDOW = 0.30       # longest stretch measured
SHORTEST = 0.08     # below this a pitch is too vague to use


def cents(frequency: float, reference: float) -> float:
    return 1200 * math.log2(frequency / reference)


def plucks(samples: np.ndarray, rate: float) -> list[tuple[int, int]]:
    """Sample ranges of the ringing after each pluck."""
    block = round(0.005 * rate)
    count = len(samples) // block
    blocks = samples[:count * block].reshape(count, block)
    level = np.sqrt(((blocks - np.median(samples)) ** 2).mean(axis=1))
    floor = max(float(np.median(level)) * 0.5, float(np.percentile(level, 10)), 1e-4)
    before = np.concatenate([np.full(4, floor), level[:-4]])
    loud = level > max(0.1 * float(level.max()), 4 * floor)
    starts = np.flatnonzero(loud & (level > 3 * np.maximum(before, floor)))
    onsets: list[int] = []
    for start in starts:
        if not onsets or start - onsets[-1] > 0.15 * rate / block:
            onsets.append(int(start))

    ranges = []
    for onset, following in zip(onsets, [*onsets[1:], count], strict=True):
        first = onset + round(SETTLE * rate / block)
        last = min(following - 1, first + round(WINDOW * rate / block))
        # Stop once the note has died away, as stopped strings do quickly.
        quiet = np.flatnonzero(level[first:last] < 3 * floor)
        if len(quiet):
            last = first + int(quiet[0])
        if (last - first) * block >= SHORTEST * rate:
            ranges.append((first * block, last * block))
    return ranges


def pitch_near(
    samples: np.ndarray, rate: float, expected: float, reach: float = 150.0,
) -> float | None:
    """Frequency of the strongest partial within ``reach`` cents of ``expected``.

    The strip's estimate says where to look, so there are no octave errors.
    Returns None when nothing there stands out, or the peak is at the edge.
    """
    size = 1 << (math.ceil(math.log2(len(samples))) + 3)
    window = np.hanning(len(samples))
    spectrum = np.abs(np.fft.rfft((samples - samples.mean()) * window, size))
    width = rate / size
    span = 2 ** (reach / 1200)
    low, high = math.floor(expected / span / width), math.ceil(expected * span / width)
    peak = low + int(np.argmax(spectrum[low:high + 1]))
    if peak in (low, high):
        return None
    surroundings = spectrum[round(low / 1.5):round(high * 1.4)]
    if spectrum[peak] < 5 * np.median(surroundings):
        return None
    left, middle, right = np.log(spectrum[peak - 1:peak + 2])
    return float((peak + 0.5 * (left - right) / (left - 2 * middle + right)) * width)
