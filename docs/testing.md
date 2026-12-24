# Test it

Before: [wire it](wiring.md).

The question is whether the strip's pitch agrees with the string's real pitch within about 3 cents, however the finger presses.

1. Measure the first-to-last guide hole distance with a ruler or calipers. Printed parts shrink, and 0.5 mm is 3 to 13 cents, more toward the bridge.
2. **Check the wiring:** `uv run rig-sense watch` shows both contact edges live.
3. **Open string:** pluck it a few times without touching it. This sets the reference pitch and the strip's total resistance, so repeat it whenever either may have drifted.

   ```sh
   uv run rig-sense record open-d
   ```
4. **Strip alone:** press at guide holes with a fixed weight on the tool, several times each. Look at the spread first, since a smooth error can be calibrated away.

   ```sh
   uv run rig-sense record hole100-1 --position 100
   uv run rig-sense calibrate recordings/hole*.npz --open recordings/open-d.npz --span 249.6
   ```
5. **Strip against pitch:** hold a note with a finger and pluck it several times. Repeat with light, firm, rolled and sideways presses at several places.

   ```sh
   uv run rig-sense record e-light --note light
   uv run rig-sense compare recordings/e-*.npz --open recordings/open-d.npz --string D
   ```

   `compare` lists the difference in cents for every pluck, then the range for each kind of press. A steady offset is harmless. What matters is how far the kinds of press differ.
6. **Drive:** measure the string's resistance, choose the series resistor, start at low current, and sweep around the expected pitch. Check how strongly a stopped string responds. Use an A, D or G: magnets pull on a steel E and shift its pitch.
