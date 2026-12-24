"""Record from the rig and compare the strip's pitch with the piezo's."""

import argparse
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import serial
from serial.tools import list_ports

from violin_trainer.rig.params import RigParameters
from violin_trainer.sensing.pitch import cents, pitch_near, plucks
from violin_trainer.sensing.protocol import PIEZO_RATE, TICKS_PER_FRAME, FrameParser, Recording
from violin_trainer.sensing.strip import Calibration, locate, total_ratio

TEENSY_VENDOR = 0x16C0
OPEN_STRINGS = {"G": 196.0, "D": 293.66, "A": 440.0, "E": 659.26}
RECORDINGS = Path("recordings")
CALIBRATION = RECORDINGS / "calibration.json"


@dataclass(frozen=True)
class Comparison:
    position: float    # bridge-side contact edge, mm from the nut
    predicted: float   # Hz, from the strip
    measured: float    # Hz, from the piezo

    @property
    def error(self) -> float:
        """Cents by which the string sounds sharp of the strip's prediction."""
        return cents(self.measured, self.predicted)


def open_frequency(recording: Recording, expected: float) -> float:
    """Median pitch of the open string's plucks."""
    samples = recording.piezo
    found = [pitch_near(samples[a:b], PIEZO_RATE, expected) for a, b in plucks(samples, PIEZO_RATE)]
    heard = [frequency for frequency in found if frequency is not None]
    if not heard:
        raise ValueError("No open-string pluck found within 150 cents of the named string")
    return float(np.median(heard))


def compare(
    recording: Recording, calibration: Calibration, open_hz: float, scale: float,
) -> list[Comparison]:
    """One result per pluck, using strip readings from the same moments as the sound."""
    if recording.lost:
        raise ValueError(f"{recording.lost} frames were lost; record it again")
    edge = calibration.position(locate(recording.strip, calibration.total).bridge_edge)
    samples = recording.piezo
    results = []
    for first, last in plucks(samples, PIEZO_RATE):
        during = edge[first // TICKS_PER_FRAME:last // TICKS_PER_FRAME]
        if np.isnan(during).mean() > 0.1:
            continue  # Open string, or the finger came off.
        position = float(np.nanmedian(during))
        predicted = open_hz * scale / (scale - position)
        measured = pitch_near(samples[first:last], PIEZO_RATE, predicted)
        if measured is not None:
            results.append(Comparison(position, predicted, measured))
    return results


def calibrate(recordings: list[Recording], total: float) -> tuple[Calibration, dict[float, list[float]]]:
    """Fit through press-tool recordings; also return each hole's readings."""
    readings: dict[float, list[float]] = defaultdict(list)
    for recording in recordings:
        if recording.position is None:
            raise ValueError("Calibration recordings need a --position")
        edge = locate(recording.strip, total).bridge_edge
        if np.isnan(edge).mean() > 0.5:
            raise ValueError(f"The string was not held down at {recording.position:g} mm")
        readings[recording.position].append(float(np.nanmedian(edge)))
    points = sorted((float(np.mean(values)), position) for position, values in readings.items())
    fractions, positions = zip(*points, strict=True)
    if len(points) < 2 or list(positions) != sorted(positions, reverse=True):
        raise ValueError("Need at least two holes, with readings in the same order as the holes")
    return Calibration(total, fractions, positions), readings


def frames(port: str | None) -> Iterator[np.void]:
    if port is None:
        found = [p.device for p in list_ports.comports() if p.vid == TEENSY_VENDOR]
        if len(found) != 1:
            raise ValueError(f"Expected one Teensy, found {found or 'none'}; pass --port")
        port = found[0]
    parser = FrameParser()
    with serial.Serial(port, timeout=1) as connection:
        while data := connection.read(max(1, connection.in_waiting)):
            yield from parser.feed(data)
    raise ValueError("The rig stopped sending data")


def take(source: Iterator[np.void], seconds: float) -> Recording:
    count = round(seconds * PIEZO_RATE / TICKS_PER_FRAME)
    return Recording(np.array([next(source) for _ in range(count)]))


def _record(args: argparse.Namespace) -> None:
    path = RECORDINGS / f"{args.name}.npz"
    if path.exists():
        raise ValueError(f"{path} already exists; choose another name")
    source = frames(args.port)
    take(source, 0.2)  # Discard whatever was queued.
    print(f"Recording {args.seconds:g} s")
    recording = replace(take(source, args.seconds), position=args.position, note=args.note)
    recording.save(path)
    print(f"Wrote {path}: {len(plucks(recording.piezo, PIEZO_RATE))} plucks, {recording.lost} lost frames")


def _watch(args: argparse.Namespace) -> None:
    source = frames(args.port)
    print("Keep fingers off the string...")
    time.sleep(0.5)
    take(source, 0.5)
    calibration = Calibration.nominal(total_ratio(take(source, 1).strip), RigParameters())
    if CALIBRATION.exists():
        calibration = replace(Calibration.load(CALIBRATION), total=calibration.total)
    while True:
        contact = locate(take(source, 0.05).strip, calibration.total)
        if np.isnan(contact.bridge_edge).any():
            line = "no contact"
        else:
            near, far = (float(calibration.position(np.median(edge, keepdims=True))[0])
                         for edge in (contact.bridge_edge, contact.nut_edge))
            line = f"bridge edge {near:6.1f} mm   nut edge {far:6.1f} mm"
        print(f"\r{line:<50}", end="", flush=True)


def _calibrate(args: argparse.Namespace) -> None:
    p = RigParameters()
    first, last = p.peg_positions[0], p.peg_positions[-1]
    stretch = (args.span or last - first) / (last - first)
    recordings = []
    for path in args.files:
        recording = Recording.load(path)
        if recording.position is not None:
            actual = first + (recording.position - first) * stretch
            recording = replace(recording, position=actual)
        recordings.append(recording)
    calibration, readings = calibrate(recordings, total_ratio(Recording.load(args.open).strip))
    print("  hole   presses   spread")
    for position, values in sorted(readings.items()):
        spread = float(np.ptp(calibration.position(np.array(values))))
        note = cents(p.scale - position + spread, p.scale - position)
        print(f"{position:6.1f}   {len(values):7d}   {spread:.2f} mm, {note:.1f} cents")
    calibration.save(CALIBRATION)
    print(f"Wrote {CALIBRATION}")


def _compare(args: argparse.Namespace) -> None:
    p = RigParameters()
    reference = Recording.load(args.open)
    open_hz = open_frequency(reference, OPEN_STRINGS[args.string])
    total = total_ratio(reference.strip)
    if CALIBRATION.exists():
        calibration = replace(Calibration.load(CALIBRATION), total=total)
    else:
        calibration = Calibration.nominal(total, p)
        print("No calibration yet: assuming a uniform strip")
    print(f"Open string {open_hz:.2f} Hz\n  position   strip Hz   piezo Hz   difference")
    by_note: dict[str, list[float]] = defaultdict(list)
    for path in args.files:
        recording = Recording.load(path)
        print(f"{path.stem} {recording.note}")
        for result in compare(recording, calibration, open_hz, p.scale):
            by_note[recording.note or "no note"].append(result.error)
            print(f"{result.position:7.1f} mm {result.predicted:10.2f} {result.measured:10.2f}"
                  f" {result.error:+8.1f} cents")
    print("\nBy note: median, and range")
    for note, errors in by_note.items():
        print(f"  {note}: {np.median(errors):+.1f}, {min(errors):+.1f} to {max(errors):+.1f}"
              f" cents over {len(errors)} plucks")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)

    watch = commands.add_parser("watch", help="show the contact position live")
    watch.set_defaults(run=_watch)
    record = commands.add_parser("record", help="save raw readings to recordings/NAME.npz")
    record.add_argument("name")
    record.add_argument("--seconds", type=float, default=5)
    record.add_argument("--position", type=float, help="press tool's hole, mm from the nut")
    record.add_argument("--note", default="", help="how it was pressed, such as light or rolled")
    record.set_defaults(run=_record)
    for command in (watch, record):
        command.add_argument("--port", help="serial port; found automatically by default")

    fit = commands.add_parser("calibrate", help="fit the strip to press-tool recordings")
    fit.add_argument("--span", type=float, help="measured distance from first to last hole, mm")
    fit.set_defaults(run=_calibrate)
    against = commands.add_parser("compare", help="strip pitch against piezo pitch, in cents")
    against.add_argument("--string", choices=OPEN_STRINGS, required=True)
    against.set_defaults(run=_compare)
    for command in (fit, against):
        command.add_argument("files", type=Path, nargs="+")
        command.add_argument("--open", type=Path, required=True,
                             help="recording of the open string, plucked and never touched")

    args = parser.parse_args()
    try:
        args.run(args)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
