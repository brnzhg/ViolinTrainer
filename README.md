# ViolinTrainer

A near-silent, portable trainer for violin left-hand practice: intonation, hand frame, chords and vibrato. It has real strings and a real neck shape, no bow and no resonating body.

The open question is how to read pitch. This repo starts with a one-string bench rig to answer it.

- **Contact:** the string touches a resistive strip when pressed, and the strip gives the position. Silent, and works for as long as the finger is down.
- **Vibration:** a piezo at the bridge hears the string's real pitch. It includes everything the finger does, but the string has to be kept moving. The plan is to pass a small alternating current through the string beside a magnet, as the [Sparksichord](https://instrumentslab.org/data/andrew/schmidt_nime2025.pdf) does.

If the two agree within about 3 cents for light, firm, rolled and sideways presses, contact alone is enough. Otherwise the strip finds the note and the vibration refines it.

![The one-string test rig, labeled](docs/images/overview.png)

## Status

The rig is designed and its firmware compiles, but nothing has been built yet. The sensing code has only been tested against a simulated strip and string.

## Guides

1. [Build the rig](docs/build.md): shopping list, printing, assembly
2. [Wire it](docs/wiring.md): schematic, breadboard layout, first power-up
3. [Test it](docs/testing.md): calibration, and comparing the strip with the string's real pitch

## Quick start

```sh
uv sync
uv run rig-build           # check for clashes, write STL and STEP to exports/rig/
uv run rig-sense --help    # record from the rig and compare pitches
uvx --from platformio pio run -d firmware/rig    # compile the firmware
```

## What is where

| Path | Contents |
|---|---|
| `src/violin_trainer/rig/` | CAD model; every dimension is in `params.py`. The breadboard layout is in `wiring.py` |
| `src/violin_trainer/sensing/` | strip position, piezo pitch and the `rig-sense` command |
| `firmware/rig/` | Teensy 4.1 firmware, which streams raw readings |
| `scripts/` | drawings for the guides, and quick renders of any model |
| `slicer/` | print settings |

STL, STEP, image and recording files worth keeping go to Git LFS. `exports/` and `slices/` are generated and ignored.
