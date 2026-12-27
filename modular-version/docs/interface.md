# Common connector, version 0.2

**Draft for discussion. Nothing has been made or tested.**

## Mechanical

| Item | Value |
|---|---|
| Footprint | 50 x 50 mm, corner radius 6 mm, plus a rear ear (9 mm) and a front ear (7 mm) |
| Rail | dovetail, 45 degrees, 3.0 mm high, 38 mm at the body, 44 mm at the face |
| Sliding gap | 0.2 mm per side. Print a test piece first |
| Lock | one M3 screw through the rear ear holds the whole stack |
| Host holes | 30.5 x 30.5 mm, M3 flat head |
| Heights | power 16 mm, sensor 14 mm, actuation 16 mm, dock 5.2 mm |

The slot is closed at the rear, so a module cannot slide out at the back. A 6 mm key in the rear half of the slot stops a reversed module before its contacts touch.

## Contacts

One row of ten, 3.6 mm apart, across the sliding direction. Each pin slides only over its own pad. Pin 1 is on the left when you look down on the module with the rear ear away from you.

| Pin | Signal | Note |
|---|---|---|
| 1, 2 | GND | |
| 3, 4 | V+ | battery voltage, limited to about 5 A for the whole stack (estimate for a closed box: 3.7 A for long periods), off until the module is recognised |
| 5 | EN | chain: each module switches on the next one, so the controller learns the order |
| 6 | 5 V | small supply for recognition, 100 mA limit |
| 7 | CAN H | CAN FD |
| 8 | CAN L | |
| 9 | ID | resistor to GND, tells the type: 10 kohm = module S, 22 kohm = module A |
| 10 | GND | signal ground |

Module P is always the top module. It gets the battery through a short cable with a plug (for example XT30), soldered to J1 of its board. The dock only holds the stack and has no contacts.

Spring pins: Mill-Max 0906-1-15-20-75-14-11-0 in the board of the module above, soldered from below. Nominal travel 0.9 mm, about 0.7 mm if the lid drops by the sliding gap; the pin allows 1.4 mm. The maker's sources differ on current: 6.5 A in the pin's data sheet, 2 A in an older catalogue. At the limit of the stack each V+ pin carries 2.5 A. **Measure the pin temperature before going above 4 A in total.**

The gold contacts are on a separate small board in the lid of modules S and A, see `pcb/contact_board`. Ground touches first.

V+ sits next to GND and EN. The power module must therefore survive a short circuit between them. Test this first on the bench with a current-limited supply.

## Messages

CAN FD frames with 11-bit numbers. Both parts of a frame run at 1 Mbit/s in the first programs. Numbers are little-endian.

| Number | From | Every | Content |
|---|---|---|---|
| 0x210 hello | S | 100 ms until accepted | "RM", version, type, serial number (4 bytes), highest current in mA, lowest and highest voltage in 0.1 V |
| 0x211 accept | P | 20 ms | serial number of the accepted module. S goes back to hello after 200 ms without it |
| 0x212 heartbeat | S | 20 ms | state |
| 0x213 sensor | S | 20 ms | byte 0: 1 motion sensor works, 2 camera found, 4 distance sensor found, 8 sensor supply on; byte 1: temperature in C; bytes 2-3: time in ms; 4-9: acceleration x, y, z in 0.001 g; 10-15: turning rate x, y, z in 0.1 degree per second |

## How a module is recognised

1. The module is locked in place. The power module sees the ID resistor.
2. It gives 5 V and switches EN on. The module starts and reports its serial number, type, version and limits over CAN.
3. The controller checks the type and total power against the limits of the host.
4. Only then does it switch V+ on. Module A is an exception: its bought motor controller cannot talk without V+, so it is recognised by its resistor and must answer within 1.5 s, otherwise V+ goes off. A motor stays still until it gets a separate start command.
5. If a module stops answering for 100 ms (to be tuned), its supply goes off. On the drone, the autopilot keeps flying without the module.

**Do not change modules with the battery connected**, until the switching circuit has been tested.
