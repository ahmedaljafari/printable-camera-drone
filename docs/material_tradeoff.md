# Material choice for the printed frame

**Current choice: PETG for the first prototype, ASA arms if the motor mounts get warm.**
Nothing has been printed yet. The table uses typical published ranges for filament, not test pieces from this project. Brand, printer and layer direction change them a lot.

| | PETG | ASA | PA12 (nylon) | PC | PA6-CF | PLA |
|---|---|---|---|---|---|---|
| Density, g/cm³ | 1.27 | 1.07 | 1.01 | 1.20 | 1.15 to 1.20 | 1.24 |
| Stiffness (E), GPa | 1.7 to 2.1 | 1.7 to 2.2 | 1.2 to 1.6 | 2.0 to 2.4 | 4 to 7 | 2.5 to 3.5 |
| Softens at about, °C | 70 to 80 | 95 to 105 | depends on load | 110 to 140 | 100 or more, dry | 55 to 60 |
| Impact behaviour | good | good | very good | very good | fair, can crack | brittle |
| Enclosed printer | no | recommended | recommended | yes | recommended | no |
| Takes up water | little | little | yes | some | yes, softer when wet | little |
| Main risk here | heat at the motors | warping of the long arms | arms bend more | warping, layer bond | nozzle wear, radio shielding | heat: **do not use** |

## What drives the choice

1. **Heat at the motor mount.** The mount is 5 mm thick and touches the motor. The strength estimate assumes 40 °C. The real temperature is unknown.
2. **Arm stiffness.** The estimate for PETG at full thrust (15.8 N) is 1.9 mm of bending, against a 2 mm design limit. Bending grows when stiffness falls, so PA12 would probably miss that limit without a thicker arm.
3. **Landing loads.** The estimated margin is only 1.7 times. A poor print could fail at about half of the load used in the check. Layer bonding matters more than the datasheet.
4. **Weight.** The parts weigh about 183 g in PETG. Changing only the density, ASA gives about 154 g.

## Weighted comparison

Scores are engineering judgement from 1 (poor) to 5 (good), not measurements.

| Criterion | Weight | PETG | ASA | PA12 | PC | PA6-CF | PLA |
|---|---|---|---|---|---|---|---|
| Heat at the motors | 0.30 | 2 | 4 | 3 | 5 | 4 | 1 |
| Impact | 0.25 | 4 | 4 | 5 | 5 | 3 | 1 |
| Stiffness | 0.20 | 3 | 3 | 2 | 3 | 5 | 4 |
| Easy to print flat, no supports | 0.25 | 5 | 3 | 3 | 1 | 2 | 5 |
| **Total** | 1.00 | **3.45** | **3.55** | **3.30** | **3.60** | **3.45** | **2.60** |

The totals of the first five are too close to separate. PETG is chosen because most labs can print it today, and because the first prototype is for fit and bench tests. Its weak point is heat, so test B5 in the [bench plan](bench_test_plan.md) decides whether the arms must change to ASA or PC.

A material change needs a new strength check, a new row in the mass budget and new test pieces.
