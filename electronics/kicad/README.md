# Optional power and filter board: specification

**This is a specification only. There is no schematic, layout or Gerber file yet, and no rule check was run.** Do not order a board from this page.

## Purpose

Joins the battery lead, current sensor, spike protection and a filtered camera supply. It is not needed if the ESC already has a current sensor and a capacitor.

## Requirements

| Item | Value | Why |
|---|---|---|
| Input | 18 to 25.2 V, 6S | battery |
| Continuous current | 35 A | 50 % motor limit gives about 34 A |
| Burst current | 140 A for up to 5 s | about 139 A without motor limit; must be proven by a heat test |
| Current sense | 0.2 mOhm, gain 100 | 20 mV per ampere: 2.8 V at 140 A, inside a 3.3 V input |
| Camera supply | battery voltage, 1 A, filtered | camera branch only |
| Board | about 36 x 25 mm, 4 layers, 2 oz outer copper | fits behind the stack; **the place is not checked in CAD** |
| Mounting | insulated, two tie slots | no room in the 30.5 mm stack |
| Mass | 12 g or less | `option` row in the mass budget |

## Calculations

- **Shunt heat:** P = I² R. At 34 A: 0.23 W. At 140 A: 3.9 W. The shunt needs a 5 W rating, wide copper and Kelvin sense tracks.
- **Camera filter:** 10 µH with 220 µF gives f = 1 / (2 pi sqrt(L C)) = 3.4 kHz. Motor switching at 24 to 48 kHz is well above that.
- **Damping:** sqrt(L / C) = 0.21 ohm. The capacitor should have a similar series resistance (0.1 to 0.3 ohm), or a small resistor in series. A very low ESR capacitor here makes the filter ring.
- **Spikes:** a TVS diode with 28 V stand-off stays off at 25.2 V, but it lets through about 45 V at its full pulse current. Check that the ESC and the capacitor survive this. A 35 V capacitor does not survive 45 V for long, so use 50 V parts for C1 and C2.
- **Sense amplifier:** use a one-way type. A type that rests at half supply cannot show 140 A at 20 mV per ampere.

## Layout rules

1. Battery and ESC pads face each other, with the shortest path. Do not trust tracks alone for 140 A: use wide areas on several layers, open solder mask, and a soldered copper strip.
2. Keep the sense tracks as a pair from the shunt to the amplifier, away from the coil.
3. Put the main capacitor and the TVS diode next to the ESC pads.
4. Fuse the camera branch before the filter.
5. Leave at least 0.5 mm between battery voltage and other nets, and mark plus and minus clearly.

## Steps before manufacture

- [ ] Draw the schematic in KiCad and pass the electrical rule check
- [ ] Choose real part numbers for every BOM line and check the datasheets
- [ ] Lay out the board and pass the design rule check
- [ ] Add the board to the CAD model and check its fit
- [ ] Review by someone with power electronics experience
- [ ] Test with a current-limited supply, then measure temperature at 35 A

The parts are in [`bom.csv`](bom.csv). They are described by value. No exact order numbers are given, because none were selected or checked.
