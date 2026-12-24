# ViolinTrainer

A near-silent, portable trainer for violin left-hand practice: intonation, hand frame, chords and vibrato. It has real strings and a real neck shape, no bow and no resonating body.

The open question is how to read pitch. This repo starts with a one-string bench rig to answer it.

- **Contact:** the string touches a resistive strip when pressed, and the strip gives the position. Silent, and works for as long as the finger is down.
- **Vibration:** a piezo at the bridge hears the string's real pitch. It includes everything the finger does, but the string has to be kept moving. The plan is to pass a small alternating current through the string beside a magnet, as the [Sparksichord](https://instrumentslab.org/data/andrew/schmidt_nime2025.pdf) does.

If the two agree within about 3 cents for light, firm, rolled and sideways presses, contact alone is enough. Otherwise the strip finds the note and the vibration refines it.

## Build the parts

```sh
uv sync
uv run rig-build       # checks for clashes, then writes STL and STEP to exports/rig/
uv run python scripts/render.py violin_trainer.rig.assembly   # PNG in exports/renders/
p1s slice exports/rig/bed.stl --profile slicer/petg.toml --rotate 0,0,45   # only fits diagonally
```

| Part | Role |
|---|---|
| `head-block` | nut, and a guitar tuner on its side |
| `bed` | flat fingerboard with the strip, 26 pairs of guide holes 10 mm apart |
| `magnet-holder` | removable, for the current-drive test |
| `tail-block` | piezo pocket and ball-end anchor |
| `saddle` | bridge, floating on the piezo |
| `press-tool` | presses the string at a repeatable place; its bridge-side edge is on the guide holes' center line |

Dimensions are in `src/violin_trainer/rig/params.py`. STL, STEP, image and recording files that are worth keeping go to Git LFS; `exports/` and `slices/` are ignored.

## Shopping list

**Mechanical**
- 2040 aluminum extrusion, 20 series, 500 mm. The slots must take M5 T-nuts
- M5 drop-in T-nuts (18), M5x8 button head screws (10), M5x16 countersunk screws (8)
- M3 heat-set inserts, 4 mm hole, up to 6 mm long (2); M3x6 pan head screws (2); M3 ring terminals (2)
- Sealed guitar tuner with a 10 mm threaded bushing (1). Measure it before printing, see below
- 3 mm brass rod, cut to 20 mm (2)
- 4 x 20 mm steel dowel pins (2)
- A violin string. Retired Dominants are ideal; a D or A first

**Strip materials to compare**, cut 6 mm wide and about 300 mm long
- VHS tape
- Velostat, as the known-poor baseline
- Another carbon-loaded resistive film
- Thin double-sided tape to stick them down

**Electronics**
- Teensy 4.1
- 27 mm piezo discs (a few, they break)
- MCP6004 quad op-amp in a DIP package
- Resistor assortment including 1 MΩ, 100 nF capacitors, 1N4148 diodes, breadboard, hookup wire
- Micro USB data cable

**Second round, only if the drive test is needed**
- Neodymium magnets, 20 x 10 x 5 mm, magnetized through the 5 mm thickness (2)
- Small audio amplifier, and a power resistor in series with the string, which is close to a short circuit

## Assemble

1. Print the head block after measuring the tuner: set `tuner_reach` (seat to string hole), `tuner_hole` and `tuner_post_diameter`.
2. Press the inserts into the bed's end faces. Stick the strip in its groove, fold it over both ends, and clamp each end with an M3 screw and ring terminal. Keep the terminals off the extrusion, which conducts.
3. Solder a wire to one end of each brass rod, then glue the rods into the nut and saddle.
4. Set the piezo in its pocket brass side up, with its solder joints over the channel. Put the saddle on top.
5. Bolt everything to the extrusion, bed against the head block, with 328 mm from nut rod to bridge rod. Fit the string and tune it slowly, watching that the saddle stays upright. Wear eye protection.

## Wire it

Everything runs from the Teensy's 3.3 V, and shares its ground. Never put more than 3.3 V on a Teensy pin.

| From | To |
|---|---|
| Nut rod or bridge rod (the string) | ground |
| Strip, bridge end | pin 2 through the series resistor, and an op-amp follower into A0 |
| Strip, nut end | pin 3 through an equal resistor, and a follower into A1 |
| Piezo | middle of two 1 MΩ resistors between 3.3 V and ground, and a follower into A2 |
| Piezo node | a 1N4148 to 3.3 V and another from ground, so a knock cannot exceed the supply |
| MCP6004 supply | 3.3 V and ground, with 100 nF across it |

The piezo's other lead goes to ground. Tie the fourth op-amp's + input to ground and its output to its - input. Pick a series resistor near the strip's end-to-end resistance, measured with a multimeter.

A strip end that is not powered carries no current, so it reads the voltage where the string touches. Powering each end in turn gives the contact edge nearest the bridge, which sets the pitch, and the edge nearest the nut, such as a held first finger. Do not use the string as an ordinary potentiometer wiper: a wider fingertip shorts more of the strip and moves the reading.

In simulation, for fingertips 3 to 12 mm wide near the fifth, the bridge-side edge moves by:

| Method | Error from finger width |
|---|---|
| Ordinary wiper | up to 7 mm |
| Unpowered end alone | up to 6 mm |
| Solving for contact width and resistance, as `sensing/strip.py` does | 0.1 mm with even pressure, about 1 mm when the middle presses harder |

There, 1 mm is about 8 cents. How much of that shows up with a real finger is what the rig is for.

## Load the firmware

```sh
uvx --from platformio pio run -d firmware/rig -t upload
```

Linux needs PJRC's [udev rules](https://www.pjrc.com/teensy/00-teensy.rules) in `/etc/udev/rules.d/` first. The firmware only streams raw readings; the laptop does the rest.

## Test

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
