# Project context

Python CAD project using build123d, managed by uv. Read [README.md](README.md) for the goal, the sensing question and the rig. Conventions follow the owner's ShoulderRest repo.

- Dimensions are millimeters. All rig dimensions live in `rig/params.py`, whose docstring defines the rig frame; parts are modeled in place in it.
- `rig/parts.py` holds printed parts, `rig/hardware.py` simplified purchased parts, `rig/assembly.py` puts them together and checks for clashes. Model any new hardware, or the clash check cannot see it.
- Record rationale the code cannot show (print, fit and sensing constraints) in the part's docstring.
- Keep viewer calls in main sections.

## Validation

Run `uv run python -m unittest discover -s tests`, `uv run mypy src tests scripts`, `uv run ruff check .` and `uv run rig-build`, then inspect a render from `scripts/render.py`. Print only when asked, through the `p1s` command.
