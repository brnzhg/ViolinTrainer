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

Dimensions are in `src/violin_trainer/rig/params.py`.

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
- Resistor assortment, 100 nF capacitors, 1N4148 diodes, breadboard, hookup wire

**Second round, only if the drive test is needed**
- Neodymium magnets, 20 x 10 x 5 mm, magnetized through the 5 mm thickness (2)
- Small audio amplifier, and a power resistor in series with the string, which is close to a short circuit

## Assemble

1. Print the head block after measuring the tuner: set `tuner_reach` (seat to string hole), `tuner_hole` and `tuner_post_diameter`.
2. Press the inserts into the bed's end faces. Stick the strip in its groove, fold it over both ends, and clamp each end with an M3 screw and ring terminal. Keep the terminals off the extrusion, which conducts.
3. Solder a wire to one end of each brass rod, then glue the rods into the nut and saddle.
4. Set the piezo in its pocket brass side up, with its solder joints over the channel. Put the saddle on top.
5. Bolt everything to the extrusion, bed against the head block, with 328 mm from nut rod to bridge rod. Fit the string and tune it slowly, watching that the saddle stays upright. Wear eye protection.

## Read the strip

Ground the string. Power one end of the strip through a known resistor and measure the voltage at both ends. The unpowered end carries no current, so it reads the voltage at the contact, and the difference between the ends gives the resistance from the powered end to the finger.

- Power the bridge end: position of the contact edge nearest the bridge, which sets the pitch.
- Power the nut end: the contact edge nearest the nut, such as a held first finger.

Do not use the string as an ordinary potentiometer wiper. The string shorts the strip across the width of the fingertip, and that skews the reading by an amount that changes with the finger.

## Test

1. Measure the first-to-last guide hole distance with a ruler or calipers. Printed parts shrink, and 0.5 mm is 3 to 13 cents, more toward the bridge.
2. **Strip alone:** press at every guide hole with a fixed weight on the tool, several times. Look at repeatability first, since a smooth error can be calibrated away.
3. **Strip against pitch:** hold a note with a finger, pluck, and record both. Expected frequency is `open * 328 / (328 - x)`. Repeat with light, firm, rolled and sideways presses at several places.
4. **Drive:** measure the string's resistance, choose the series resistor, start at low current, and sweep around the expected pitch. Check how strongly a stopped string responds. Use an A, D or G: magnets pull on a steel E and shift its pitch.
