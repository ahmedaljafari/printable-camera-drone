# Reconfigurable smart modules

Hardware design for three machines that share the same modules: an observation drone, a robot joint and an antenna turntable.
Ahmed Aljafari, Technical University of Cluj-Napoca.

> **Status: 3D design, calculations, three board designs, control logic and learned models tested in simulation.** Nothing has been printed, made or tested on real parts. No engineer has reviewed the boards yet.

| Module | Does | Used on |
|---|---|---|
| Power and communication (P) | power switch, 5 V, CAN link, recognises the others | all three |
| Sensor (S) | small camera, distance sensor, motion sensor | drone |
| Actuation (A) | runs one turning motor | robot joint, antenna |

The tests in `software/tests` were run on the author's computer. They are not part of the automatic checks on GitHub.

No weapons, weapon mounts, targeting or signal jamming.

## Main figures (estimates)

| | Before | With P + S modules |
|---|---|---|
| Drone mass | 690 g | 820 g |
| Hover time | 4.4 to 4.9 min | 3.9 to 4.3 min |
| Lift to weight at the 50 % motor limit | 3.5 | 2.9 |

Antenna turntable: holds a 150 x 150 mm panel in 10 m/s wind with a margin of 2.6. Robot joint: moves 50 g at 120 mm with a margin of 2.5.

## Files

- `docs/report.pdf`: the report
- `docs/build_guide.pdf`: step-by-step build and first-test guide
- `docs/interface.md`: the common connector
- `docs/bom.csv`: parts list
- `pcb/power_module`: circuit board of module P (KiCad 10), with its own guide
- `pcb/sensor_module`: circuit board of module S, with its own guide
- `pcb/contact_board`: small board with the gold contacts for modules S and A
- `software`: control logic, programs of boards P and S, tests, learned models and the pattern tool, with its own guide
- `cad/interactive`: source of the interactive 3D drone (3D Builds page): fly it, swap a module, build steps
- `cad/stl`, `cad/step`: 10 printable parts and 3 assemblies
- `cad/build.py`: makes all CAD files and checks for overlaps (FreeCAD 1.1)
- `cad/motion_check.py`: turns the antenna and the arm and looks for collisions
- `calc/hardware_checks.py`: mass, hover time, torque, heat, strength (uses the data of the first drone in the folder above)

## Known limits

- The board programs have only run on virtual boards. Taking pictures and measuring distance are not written yet.
- The learned models know only simulated motors. Expect lower results on real ones.
- The drone modules have only 6.8 mm of ground clearance. Land on flat ground.
- The distance sensor cannot measure below 20 mm, so it needs help from the motion sensor to confirm touchdown.
- The taller drone legs twist the arm 1.6 times more in a side knock. The arm was not checked for this.
- A closed box can lose only about 1.4 W. The actuation module must stay at low current until its temperature is measured.
- The whole stack is limited to about 5 A. Heat allows only about 3.7 A for long periods in the closed box (estimate).
- The robot link must be limited in software to about 260 degrees. It would hit its base below that.
- The camera cable of module S must be compared with the board before ordering: contact order and contact side.
- Motor hole positions, camera size and spring pin length must be checked on the real parts.
