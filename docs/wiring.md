# Wire it

Before: [build the rig](build.md). Next: [test it](testing.md).

Everything runs from the Teensy's 3.3 V. **Never put more than 3.3 V on a Teensy pin**, and unplug USB while changing wires.

## The circuit

![Schematic of the strip and piezo circuits](images/schematic.svg)

Pick R1 and R2 equal, near the strip's end-to-end resistance measured with a multimeter. D1 and D2 keep a knock on the piezo from exceeding the supply.

## The breadboard

![Breadboard layout, hole by hole](images/breadboard.svg)

[Open it full size](images/breadboard.svg). The layout is traced against the circuit and the firmware's pin numbers by `tests/test_wiring.py`.

- The Teensy's USB socket hangs off the left edge, with pin 0 in the bottom row.
- The chip's notch and pin 1 dot are on the left, with pin 1 in e32.
- A diode's black band goes in the higher-numbered column, for both diodes.
- Some boards split their power rails in the middle. If yours does, join the halves with a wire.

| From the rig | To |
|---|---|
| String, from the nut rod | bottom − rail |
| Strip, bridge end | a34 |
| Strip, nut end | a36 |
| Piezo, ceramic | i36 |
| Piezo, brass | top − rail |

## First power-up

1. With USB unplugged, check with a multimeter that + and − are not shorted on either rail.
2. Load the firmware:

   ```sh
   uvx --from platformio pio run -d firmware/rig -t upload
   ```

   Linux needs PJRC's [udev rules](https://www.pjrc.com/teensy/00-teensy.rules) in `/etc/udev/rules.d/` first.
3. Check that both + rails read 3.3 V, and that f38, the piezo amplifier's output, sits near 1.65 V.
4. Run `uv run rig-sense watch` with nothing touching the string. It should say `no contact`. Then press the string and slide: the bridge edge should follow your finger.

| Problem | Likely cause |
|---|---|
| Always in contact | string touching the strip near the nut, or a terminal touching the extrusion |
| Position runs backwards | strip ends swapped between a34 and a36 |
| Never in contact | strip's conductive side facing down, or no ground on the nut rod |
| Position jumps | loose ring terminal, or tarnished string |

## Why both ends are measured

A strip end that is not powered carries no current, so it reads the voltage where the string touches. Powering each end in turn gives the contact edge nearest the bridge, which sets the pitch, and the edge nearest the nut, such as a held first finger. Do not use the string as an ordinary potentiometer wiper: a wider fingertip shorts more of the strip and moves the reading.

In simulation, for fingertips 3 to 12 mm wide near the fifth, the bridge-side edge moves by:

| Method | Error from finger width |
|---|---|
| Ordinary wiper | up to 7 mm |
| Unpowered end alone | up to 6 mm |
| Solving for contact width and resistance, as `sensing/strip.py` does | 0.1 mm with even pressure, about 1 mm when the middle presses harder |

There, 1 mm is about 8 cents. How much of that shows up with a real finger is what the rig is for.
