# Board of module P: power and communication

40 x 36 mm, 4 copper layers, 1.6 mm. KiCad 10. **Draft 0.1. Not built or tested.**

What it does: takes the battery voltage, protects it, makes 5 V and 3.3 V, recognises the module below it and only then switches the battery voltage on for that module.

| Part | Job | Main value |
|---|---|---|
| F1, Q1, D2 | fuse, reverse battery protection, surge clamp | 7 A, 40 V transistor, 28 V |
| U1 TPS26631 | main switch, off by default, stays off after a fault | 4.9 A limit, up to 9.9 A for 25 ms |
| U2 LM5164, U3 | 5 V and 3.3 V supplies | 1 A, 300 kHz |
| U4 TPS2553 | small 5 V supply for recognition | 110 to 150 mA limit |
| U5 STM32G431 | controller with CAN FD | 16 MHz crystal |
| U6 TCAN334G | CAN bus driver | 3.3 V |

## Files

- `power_module.kicad_pro`: open this in KiCad
- `schematic.pdf`: the drawing
- `parts.csv`: parts for the board
- `fabrication/`: Gerber, drill and part-position files. **Do not order before the review below**
- `power_module.step`: 3D model of the board
- `check_values.py`: recalculates the values from the makers' formulas
- `fit_check.py`: puts the finished board into the 3D case and looks for collisions
- `parts.py`, `layout.py`, `make_schematic.py`, `make_board.py`, `finish_board.py`, `routing.ses`: the scripts and track data that made the board. **Running them again replaces the drawing and the tracks.**

## Before ordering

1. Have an electronics engineer review the drawing and the board.
2. J2 is made for Mill-Max 0906-1-15-20-75-14-11-0 spring pins (0.6 mm holes), fitted from below. Try one pin in one hole first. The battery cable goes to J1.
3. Check that all parts are available, and the crystal's load value.
4. Put a fuse in the battery lead too.

## First tests, with a current-limited supply and no battery

1. 24 V at 0.1 A: check 5 V and 3.3 V. V+ on J2 must stay at zero.
2. Load the program, then switch V+ on without a load.
3. Raise the load in steps of 1 A and measure the temperature of U1 and Q1.
4. Short V+ to ground through the supply's current limit, then with a larger limit. The switch must turn off and stay off.

A closed plastic box can lose about 1.4 W. That allows roughly 3.7 A for long periods, by estimate.
