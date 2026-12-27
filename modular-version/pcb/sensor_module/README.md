# Board of module S: camera, distance and motion sensors

44 x 36.8 mm, 4 copper layers, 1.6 mm. KiCad 10. **Draft 0.1. Not built or tested.**

What it does: tells the power module that it is present, takes 3.3 V for its sensors from the battery voltage once that is switched on, reads the camera and the two sensors, and sends results over CAN.

| Part | Job | Main value |
|---|---|---|
| J1, F1, D1 | wires to the lid contacts, fuse, protection of the EN input | 1 A |
| U2 TLV75533 | small 3.3 V supply for recognition, from the 5 V contact | below 100 mA |
| U1 LM5164 | 3.3 V for the sensors, from V+ | 1 A, 300 kHz |
| U3 TPS2116 | picks the sensor supply when it is there, otherwise the small one | switches between 2.6 and 3.1 V |
| U4 STM32H563 | controller with camera input and CAN FD | 640 KB memory, 16 MHz crystal |
| U5 TCAN334G | CAN bus driver | 3.3 V |
| U6 VL53L5CX | distance, 8 x 8 zones | 2 cm to 4 m |
| U7 LSM6DSO | motion, 6 axes | |
| J2, U8, U9 | OV2640 camera and its 2.8 V and 1.2 V supplies | 24 contacts, 0.5 mm |

The power module uses a smaller controller. It has no camera input, so this board needs the STM32H563.

All parts are on the side that faces the ground. The wires to the lid are soldered on the other side.

## Files

- `sensor_module.kicad_pro`: open this in KiCad
- `schematic.pdf`: the drawing
- `parts.csv`: parts for the board
- `fabrication/`: Gerber, drill and part-position files. **Do not order before the review below**
- `sensor_module.step`: 3D model of the board
- `check_values.py`: recalculates the values from the makers' data
- `fit_check.py`: puts the board into the 3D case and tests collisions, camera space and the free view of the distance sensor
- `picture_with_camera.py`: adds a simple camera model to a copy of the board, for pictures
- `parts.py`, `layout.py`, `make_schematic.py`, `make_board.py`, `finish_board.py`, `routing.ses`: the scripts and track data that made the board. **Running them again replaces the drawing and the tracks.**

## Before ordering

1. Have an electronics engineer review the drawing and the board.
2. **Buy the camera first and compare it with J2.** Check which end of its cable is contact 1. The two sources used agree on the order but count from opposite ends. A reversed cable would put supply voltage on signal contacts.
3. Check on which side of the cable its contacts are. F32R has contacts below, F32Q above. Both fit the same pads.
4. Measure the camera head, lens and cable. The case assumes an 8 mm lens and a 21 x 12.5 x 5.85 mm camera. Cable folding was not modelled.
5. Check that all parts are available, and the crystal's load value.

## First tests, with a current-limited supply and without the camera

1. 5 V at 0.1 A on contact 6: the controller must get 3.3 V, the sensor supply must stay at zero.
2. 24 V at 0.1 A on V+: check 3.3 V, then 2.8 V and 1.2 V at J2.
3. Load the program. While the sensors have no supply (SENS_OK low), it must keep every camera and distance sensor pin as an input.
4. Fit the camera last.

Heat: about 1.0 W in normal use, by estimate. The closed box can lose about 1.3 W. With every part at its highest current it would be 1.8 W, so the program must watch the temperature and slow down.
