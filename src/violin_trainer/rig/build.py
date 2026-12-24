"""Export the rig's printed parts as STL and STEP: ``uv run rig-build``."""

from pathlib import Path

from build123d import Axis, export_step, export_stl

from violin_trainer.rig.assembly import clashes, printed_parts, purchased_parts
from violin_trainer.rig.params import RigParameters

OUTPUT = Path("exports/rig")


def main() -> None:
    parameters = RigParameters()
    printed = printed_parts(parameters)
    overlaps = clashes([*printed, *purchased_parts(parameters)])
    if overlaps:
        raise SystemExit("\n".join(f"{a} overlaps {b} by {v:.2f} mm³" for a, b, v in overlaps))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for part in printed:
        # The press tool prints platform down; everything else as modeled.
        oriented = part.rotate(Axis.X, 180) if part.label == "press tool" else part
        box = oriented.bounding_box()
        oriented = oriented.translate((-box.center().X, -box.center().Y, -box.min.Z))
        name = part.label.replace(" ", "-")
        export_stl(oriented, OUTPUT / f"{name}.stl")
        export_step(oriented, OUTPUT / f"{name}.step")
        size = " x ".join(f"{side:.1f}" for side in box.size)
        print(f"{name}: {size} mm, {part.volume / 1000:.1f} cm³")


if __name__ == "__main__":
    main()
