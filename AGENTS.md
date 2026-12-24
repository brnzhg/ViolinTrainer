# Project context

Python CAD project using build123d, managed by uv. Read [README.md](README.md) for the goal and layout, and `docs/` for how the rig is built, wired and tested.

- Dimensions are millimeters. All rig dimensions live in `rig/params.py`, whose docstring defines the rig frame; parts are modeled in place in it.
- `rig/parts.py` holds printed parts, `rig/hardware.py` simplified purchased parts, `rig/assembly.py` puts them together and checks for clashes. Model any new hardware, or the clash check cannot see it.
- Record rationale the code cannot show (print, fit and sensing constraints) in the part's docstring.
- `firmware/rig/` only streams raw readings. `sensing/` interprets them on the laptop. Change `frame.h` and `sensing/protocol.py` together.
- `tests/test_sensing.py` simulates the strip as a resistor ladder. Check changes to `sensing/strip.py` against uneven finger pressure too, not only the uniform contact its math assumes.
- Keep README.md an overview and put detail in `docs/`. After changing the rig or its wiring, rerun `scripts/draw_assembly.py` and `scripts/draw_wiring.py`, look at the pictures, and update the guides. Commit a picture only when it changed: each version stays in LFS.
- `rig/wiring.py` is the breadboard layout; `tests/test_wiring.py` holds the intended circuit. Never change the test just to match the layout.
- Large files go to Git LFS (`.gitattributes`). Add new binary types there before committing one.
- Keep viewer calls in main sections.

## Validation

Run `uv run python -m unittest discover -s tests`, `uv run mypy src tests scripts`, `uv run ruff check .` and `uv run rig-build`, then inspect a render from `scripts/render.py`. For firmware, run `uvx --from platformio pio run -d firmware/rig`. Print only when asked, through the `p1s` command.
