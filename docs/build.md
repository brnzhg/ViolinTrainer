# Build the rig

Next: [wire it](wiring.md).

![Exploded view of the rig](images/exploded.png)

## Shopping list

**Mechanical**
- 2040 aluminum extrusion, 20 series, 500 mm. The slots must take M5 T-nuts
- M5 drop-in T-nuts (18), M5x8 button head screws (10), M5x16 countersunk screws (8)
- M3 heat-set inserts, 4 mm hole, up to 6 mm long (2); M3x6 pan head screws (2); M3 ring terminals (2)
- Sealed guitar tuner with a 10 mm threaded bushing (1). Measure it before printing the head block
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
- Resistor assortment including 1 MΩ, 100 nF capacitors, 1N4148 diodes, 830-point breadboard, hookup wire
- Micro USB data cable

**Second round, only if the drive test is needed**
- Neodymium magnets, 20 x 10 x 5 mm, magnetized through the 5 mm thickness (2)
- Small audio amplifier, and a power resistor in series with the string, which is close to a short circuit

## Print

Measure the tuner first, and set these in `src/violin_trainer/rig/params.py`:

- `tuner_reach`: from the face that sits against the head block to the string hole in the post
- `tuner_hole`: hole for the threaded bushing
- `tuner_post_diameter`

```sh
uv run rig-build
cd exports/rig
p1s slice bed.stl --profile ../../slicer/petg.toml --rotate 0,0,45    # only fits diagonally
p1s slice head-block.stl tail-block.stl saddle.stl magnet-holder.stl press-tool.stl --profile ../../slicer/petg.toml --name small-parts
```

| Part | Role |
|---|---|
| `head-block` | nut, and a guitar tuner on its side |
| `bed` | flat fingerboard with the strip, 26 pairs of guide holes 10 mm apart |
| `magnet-holder` | removable, for the current-drive test |
| `tail-block` | piezo pocket and ball-end anchor |
| `saddle` | bridge, resting on the piezo |
| `press-tool` | presses the string at a repeatable place |

## Assemble

### 1. Strip

![Cutaway of the nut end, showing the strip clamped under a screw](images/strip-end.png)

1. Press a heat-set insert into each end of the bed.
2. Find the strip's conductive side with a multimeter. It faces out all the way round, so that both the string and the terminals touch it.
3. Stick the strip in its groove with double-sided tape and fold it over both rounded ends. Punch a 3 mm hole over each insert, and clamp each end with a ring terminal and an M3x6 screw.
4. Leave a wire on each terminal. The aluminum extrusion conducts, so keep terminals and strip off it. Tape under the ends if in doubt.

### 2. Bridge and piezo

![Cutaway of the bridge, saddle and piezo](images/bridge.png)

1. Solder thin leads to the piezo, one to the brass and one to the ceramic, both on the ceramic side. Keep the joints flat.
2. Lay it brass side up, with joints and leads in the channel. It must lie flat, because bending cracks the ceramic.
3. Glue a brass rod into the saddle's groove, and set the saddle on the piezo without glue.

### 3. Head

![The head block, with the string's path over the nut](images/head.png)

1. Solder a ground wire to one end of the other brass rod, then glue it into the nut's groove.
2. Clamp the tuner through the cheek with its own bushing.

### 4. Bolt it together

Drop the T-nuts into the extrusion's slots and bolt on, in order:

1. Head block, with M5x8 button heads.
2. Bed, against the head block, with M5x16 countersunk screws. Lead the nut-end wire out through the side channel first.
3. Tail block, with **328 mm from nut rod to bridge rod**.
4. Magnet holder, only for the drive test.

### 5. String

1. Drop the ball end into its seat, and lead the string over the bridge rod, over the nut rod and between the fins.
2. Wind it so that it leaves the **underside** of the tuner's post.
3. Tune up slowly, wearing eye protection. Watch that the saddle stays upright.

### 6. Press tool

![The press tool, with its pins in the bed's guide holes](images/press-tool.png)

Push the two dowel pins into the platform. They only guide the tool, so your hand or a weight sets the force. The blade's bridge-side edge lies in line with the pins: with the pins in the holes at 110 mm, the string is stopped at 110 mm.
