# Printable camera drone

A small quadcopter with a 3D-printed frame for hobby and university use. Ahmed Aljafari, Technical University of Cluj-Napoca.

![The drone, computer picture](media/hero.jpg)

> **Status: design and simulation only (`v0.1.0-cad-sim`).** Nobody has printed, wired or flown this drone. The pictures and the flight in the film are computer animation.

## Safety first

> [!CAUTION]
> - **Propellers off for all bench work.** The blades have no guards.
> - **Unplug the battery before anyone comes near.**
> - **Keep the 50 % motor limit on.** Without it, the motors ask for about 139 A and the battery is rated for 132 A.
> - **The printed motor mounts may soften.** PETG softens at about 70 to 80 °C and the real temperature is unknown. Do test B5 first.
> - **LiPo batteries can burn.** Never charge them alone. Use a smoke stopper at the first power-up.
> - **If one motor stops, this drone falls.** Never fly over people.
> - Check your national drone rules. This drone is over 250 g and has a camera.
>
> Have someone qualified review the design before you build it.

## Verified vs. estimated

**Checked in CAD** means checked on the computer model. **No figure here was measured on hardware.**

| Item | Value | Level | Evidence |
|---|---|---|---|
| Printed parts | 6 designs, 12 pieces, closed solids | Checked in CAD | `scripts/check_repo.py`, every push |
| Print bed | fits 220 x 220 mm, no supports | Checked in CAD | [tolerance checks](cad/tolerance_checks.md) |
| Parts do not overlap | as assembled | Checked in CAD | [tolerance checks](cad/tolerance_checks.md) |
| Blade to frame | 4.96 mm at the closest point | Checked in CAD | [tolerance checks](cad/tolerance_checks.md) |
| Blade to blade | about 30 mm | Calculated | the automatic sweep gave no result |
| Camera tilt | 0 to 30°, no overlap | Checked in CAD | [tolerance checks](cad/tolerance_checks.md) |
| Mass | 655 g, 690 g with wiring | Estimated | [mass budget](simulation/budget/mass_budget.csv) |
| Balance | 0.5 mm from the centre | Estimated | `scripts/verify_budget.py` |
| Thrust-to-weight, no motor limit | 7.0:1 half charged, 8.8:1 full | Estimated from a seller's figure | same |
| Thrust-to-weight, 50 % limit | 3.5:1 | Estimated from tests of similar motors | same |
| Hover time | **4.4 to 4.9 min** | Estimated from tests of similar motors | [battery model](simulation/budget/battery_sag_model.py) |
| Arm strength | 4.4x at full thrust, 1.7x at a 200 N landing | Estimated | [load cases](cad/tolerance_checks.md#strength-estimates), good PETG print assumed |
| Control and fail-safe | all model targets met | Simulated | [control model](simulation/control/pid_fail_safe_sim.py) |
| Motor mount temperature | unknown | **Not tested** | [bench plan, B5](docs/bench_test_plan.md) |
| Vibration, crashes, radio range, noise | unknown | **Not tested** | [bench plan](docs/bench_test_plan.md) |

### Revised estimate: hover time

The first notes said 6 to 9 minutes. The film now shows the new estimate, rounded to 4 to 5 minutes. Thrust-stand data for two similar motors gives about 2.5 to 2.8 g/W near hover, so the model now gives **4.4 to 4.9 minutes** with 20 % charge left. The theoretical best case is 10.7 minutes. Neither figure is measured, and the thrust-stand data has no point between about 60 and 200 g per motor, where hover (173 g) lies. Plan first flights for 3.5 minutes until test B7 is done.

![Battery model](simulation/results/battery_sag.png)

## What is in here

```text
printable-camera-drone/
├── README.md, LICENSE, CITATION.cff, requirements.txt, SHA256SUMS
├── .github/workflows/ci.yml       checks on every push and pull request
├── cad/
│   ├── stl/                       6 parts; x4 means print four
│   ├── 3mf/                       two full plates for a 220 mm bed
│   ├── step/drone_assembly.step   opens in most CAD programs
│   ├── source/                    parametric text source
│   └── tolerance_checks.md
├── simulation/
│   ├── params.json                every assumption, with source and status
│   ├── powertrain.py              shared battery and motor model
│   ├── budget/                    mass_budget.csv, battery_sag_model.py
│   ├── control/                   pid_fail_safe_sim.py
│   └── results/                   plots and numbers written by the scripts
├── electronics/
│   ├── wiring_diagram.md
│   └── kicad/                     power board specification and parts list
├── docs/                          materials, FMEA, bench test plan
├── scripts/                       verify_budget.py, check_repo.py, make_checksums.py
├── tests/                         tests, including budgets that must fail
├── modular-version/               newer drone with modules: boards, programs, 3D parts
├── release/                       release checklist
└── media/                         film, pictures, film source
```

## Run the checks

Python 3.10 or newer.

```bash
pip install -r requirements.txt
python scripts/verify_budget.py
python simulation/budget/battery_sag_model.py
python simulation/control/pid_fail_safe_sim.py --check
python scripts/check_repo.py
pytest
```

`verify_budget.py` shows one warning on purpose: battery current without the motor limit. With `--strict` it becomes a failure.

## Control and fail-safe model

![Control model](simulation/results/control_failsafe.png)

| Event | What the model does |
|---|---|
| Radio gap under 1 s | stays level, then normal flight |
| Radio lost for 1 s | descends without a height sensor at about 1.1 to 2.2 m/s; motors off after 10 s |
| Cell under 3.5 V for 2 s, filtered | warns the pilot |
| Cell under 3.3 V for 2 s, filtered | descends, motors off after 10 s |
| Motors at their limit for 0.3 s | halves the angle request and cuts the climb by 10 % |
| Tilt over 75° | motors off |

**Weak points the model shows:**

- There is no touchdown sensor. After a landing from 5 m the propellers keep turning on the ground for about 5 s. A real build must detect the landing.
- From above about 11 m the 10 s timer can stop the motors in the air.
- With a weak battery, a sudden strong side load (0.25 N m) during a 40° turn flips the drone. The fail-safe then only stops the motors.
- If the pilot keeps asking for too much, the model switches in and out of the reduced mode about once a second.
 This is a design model without yaw: **do not copy its gains into a flight controller.**

## Build

1. Print the two plates in [`cad/3mf`](cad/3mf), or the single [`stl`](cad/stl) files. PETG, 0.2 mm layers, no supports. Not PLA. See [materials](docs/material_tradeoff.md).

   | Part | Walls | Infill |
   |---|---|---|
   | Arm (4) | 5 | 60 % |
   | Leg (4) | 4 | 40 % |
   | Bottom and middle plate | 4 | 50 % |
   | Battery deck, camera mount | 4 | 40 % |
2. Buy the parts in the [mass budget](simulation/budget/mass_budget.csv). Check the motor holes: four M3 on a 16 mm **circle**.
3. Assemble: motors and legs on the arms, arms on the bottom plate, middle plate, electronics, camera, battery deck, battery. **Propellers last, with the battery unplugged.**
4. Wire it as in the [wiring plan](electronics/wiring_diagram.md).
5. Follow the [bench test plan](docs/bench_test_plan.md) before any flight.

![Assembly, computer picture](media/assembly.jpg)

[Watch the 1-minute film](media/assembly_film.mp4) (no sound). It shows printing, assembly and an animated flight.

### New version with smart modules

[![Title picture of the film](media/modular_drone_film.jpg)](media/modular_drone_film.mp4)

[Watch the 1-minute film of the modular version](media/modular_drone_film.mp4) (no sound, 47 MB). It shows a newer version of the drone: assembly, two circuit boards, modules that slide in, their start-up and an animated flight.

This version is also **computer design and simulation only**; nothing was built or flown. It is heavier (820 g, calculated), its hover time (about 4 minutes) is calculated, and the start-up times come from a simulation of the boards. All its design files are in [`modular-version/`](modular-version/README.md): circuit boards, board programs, 3D parts, report and build guide. The rest of this repository belongs to the first version.

## Known problems

- Hover time is shorter than first claimed.
- Without the motor limit, current is above the battery rating.
- No blade guards in the CAD model, and no touchdown sensor.
- The flight controller sits on hard spacers. A soft mount is proposed but not checked for fit.
- The optional power board is a specification only and does not fit in the stack.
- One wall of 0.29 mm between engraved letters on the bottom plate, judged cosmetic.
- The `cad/source` files need the Partdown tool from Claude's 3D Builds. Use the STEP file in other programs.

## Sources

- Motor size: [2207 drawing, MIKROE](https://cdn.sparkfun.com/assets/a/d/c/e/0/MIKROE_2207V-2500KV_BLDC_Motor_Specs.pdf)
- Full-throttle thrust and current: [MAD BSC2207.5, reseller page](https://rcdrone.top/products/src-mad-664-bsc-2207-5-fpv-drone-motor). Its test used a 51466 propeller, this design uses a 51433
- Thrust-stand data: [DYS Storm 2207](https://www.miniquadtestbench.com/dys-storm-2207-1750kv.html) and [T-Motor F60 Pro II](https://miniquadtestbench.com/t-motor-f60-proii-1750kv.html), Miniquad Test Bench
- Battery: [6S 1100 mAh listing](https://hobbyking.com/en_us/lipo-1100mah-6s-120c-xt60.html). Electronics: [F7 and 55 A stack](https://www.getfpv.com/discontinued/t-motor-f7-stack-f7-fc-f55a-pro-ii-3-6s-4-in-1-esc-combo.html). Propeller: [Gemfan 51433](https://www.pyrodrone.com/products/gemfan-hurricane-51433-3-tri-prop)

Made with help from Claude. Licence: [MIT](LICENSE).
