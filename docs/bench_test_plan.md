# Bench test plan

**No test in this plan has been done yet.** Each one replaces an estimate with a measurement. Stop at the first failure.

## Rules for every test

- **Propellers off**, except in B4 and B5. There, one motor runs on a fixed thrust stand behind a shield, never on the airframe and never held by hand.
- Safety glasses on. A second person is present and can cut the power.
- First power-up through a current-limited smoke stopper.
- Charge and store LiPo packs on a surface that cannot burn. Never leave them charging alone.
- Unplug the battery before touching the drone.

## Tests

| ID | Test | Method | Estimate | Pass limit | Result |
|---|---|---|---|---|---|
| B0 | Safety check | Read the rules above, mark the area, check the power cut-off | | all done | not done |
| B1 | Fit and weight | Print one set, assemble, weigh each part, find the balance point | 655 g, 690 g with wiring, CG 0.5 mm from centre | 670 to 710 g with wiring; CG within 5 mm; no contact when propellers are turned by hand | not done |
| B2 | Frame load | Clamp the body, hang weight at one motor mount; push one leg on a scale; pull the battery | 1.9 mm at 15.8 N; 1.7x margin at 200 N | under 2.5 mm at 15.8 N (1.6 kg); **spare** arm and leg hold 200 N up and the leg 120 N sideways without a crack; strap holds 20 N. Do not fly the loaded spares | not done |
| B3 | Electronics | Smoke stopper, then supply with 2 A limit; oscilloscope on the camera supply | 6 W without motors | no short; under 10 W; ripple under 100 mV peak to peak | not done |
| B4 | Thrust stand, shielded | One motor and propeller, throttle steps 10 to 50 %, then short 100 % bursts; log thrust, volts, amps | 598 g or more at 50 %; about 1,600 g at 100 %; 2.5 to 2.8 g/W at hover thrust (173 g) | 50 % gives at least 345 g (2:1); under 42 A at 100 % | not done |
| B5 | Motor mount heat, shielded | Printed arm on the stand, 173 g of thrust for 5 min, sensor under the motor | unknown; the strength check assumes 40 °C | at most 40 °C: go on. 40 to 60 °C: repeat the strength check at the measured temperature before any flight. Over 60 °C: change the arm material | not done |
| B6 | Fail-safe, propellers off | Arm, then switch the transmitter off; repeat 10 times; repeat with a 0.5 s gap | hold 1 s, landing, then off | motors stop every time, within the time set; a short gap does not stop them; **landing detection stops the motors when the frame touches the ground** | not done |
| B7 | Battery | Discharge at 11 A into a load to 3.5 V per cell; measure cell resistance | 4.4 to 4.9 min; 3 mOhm per cell | at least 4 min; every cell under 5 mOhm; pack under 60 °C | not done |
| B8 | Vibration, propellers off | Spin each motor to 50 %, log the gyro, hard spacers and then soft mount | unknown | no clear peak above the noise of the other motors; best mount chosen | not done |

B8 without propellers finds bad motors, but not propeller imbalance. Balance the propellers separately.

## After each test

1. Save the raw log as `docs/results/<ID>_<date>.csv`, with the instrument and its accuracy.
2. Put the measured value into `simulation/params.json` or `mass_budget.csv` and set its status to `measured`.
3. Run `python scripts/verify_budget.py` and both simulations again.
4. Move the row in the README table from "Estimated" to "Measured".

## Before a first flight

All of B0 to B8 pass, someone qualified has reviewed the design, and the national drone rules are met. The drone is over 250 g and has a camera. In the EU a home-built drone of this weight normally flies in subcategory A3: no uninvolved people, and 150 m from built-up areas. Check the current rules of your country.

First flight: 50 % motor limit, 1 minute of hover, land, disarm, unplug, then check the screws and the motor temperature.
