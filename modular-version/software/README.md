# Software of the modules

**Tested only on a computer, never on real boards.** The programs for boards P and S build for the real chips and run on virtual boards. Two parts are still missing: taking pictures and measuring distance.

| Folder | What it is |
|---|---|
| `core/` | decision logic in plain C, the same code for the boards and for the tests; `rm_board.h` lists the pins of both boards |
| `firmware/` | programs of board P (`power.c`) and board S (`sensor.c`); `build.py` makes `output/power.hex` and `output/sensor.hex` |
| `simulation/` | `bench.py`: virtual test bench for the logic. `boards.py`: strict virtual copies of the two boards that run the real programs unchanged |
| `tests/` | 40 tests, one of them with more than 300,000 simulated milliseconds of random events |
| `ml/` | simulated motors, training and tuning |
| `camouflage/` | colour pattern and cutting drawing for a fabric cover on the turntable base |

## What the logic does

1. **Recognition.** The resistor tells the type: 10 kohm = sensor, 22 kohm = motor controller. Battery voltage is switched on only after the checks. Each machine has its own list of allowed modules: the drone accepts only S, the ground machines only A.
2. **Protection.** Removal, short circuit, lost contact, heat, long high current or an empty battery switches the module off. It stays off until someone clears the fault.
3. **Motor.** It never moves by itself. Limits for angle, speed, acceleration and torque. Without a fresh command for 0.5 s it brakes and holds.
4. **Landing.** Uses distance and motion together, because the distance sensor is blind below 20 mm. It only informs; it never stops the flight motors.
5. **Radio link watch.** Only listens: counts missing packets and asks for the safe mode when the link is lost. On the drone, set the autopilot's own failsafe as well. That one must do the real work.

The time limits and thresholds are first choices and must be tuned on the real machine.

## Programs of the two boards

- **P** measures current, voltages, temperature and the type resistor every millisecond, asks the logic and drives the switches. If a measurement fails, everything goes off.
- **S** reports itself, keeps all sensor pins off until the sensor supply is stable, then looks for the camera and the distance sensor and sends the motion values 50 times per second.
- A watchdog restarts a board that hangs for 100 ms. V+ goes off with the restart. The watchdog, start-up code and real time behaviour cannot be tested on the virtual boards.
- Both run at 16 MHz from the crystal. If the crystal does not start, nothing is switched on.
- To clear a fault on board P: unplug the battery, take the module out, find the cause, put it back.
- The temperature sensor type on board P is not chosen yet. The program assumes B = 3380 K, which reads warm rather than cold.

Flashes of the lamp on board P after a fault: 1 type resistor, 2 module silent, 3 wrong type, 4 wrong version, 5 needs too much current, 6 wrong voltage, 7 short on 5 V, 8 main switch fault, 9 no output voltage, 10 contact lost, 11 too hot, 12 long high current, 13 battery empty, 14 module changed.

## Learned models, results in simulation

| | New simulated units | Harder units (wider spread, twice the noise) |
|---|---|---|
| Recognise the load (motor only, empty arm, loaded arm, antenna) | 93.2 % | 83.2 % |
| Recognise a motor fault (friction, weak motor, loose joint, obstacle) | 97.4 % | 91.2 % |

- Input: one test move of 4 seconds, below 30 degrees each way. The answer is "not sure" when the probability is below 70 %.
- Weak points: an empty arm looks like a bare motor in about 15 % of cases, and 12 % of loose joints are missed.
- The fault model compares with a first healthy move of the same machine. Record that move after assembly.
- **Real motors will give lower results.** Record real data and train again before using it.
- Tuning: after 20 trial moves the error score fell, for example from 6.9 to 2.32 with the loaded arm. **The learned search was not better than random search** (2.11). With only two gains, simple search is enough.
- `tuning.json` gains are simulated, in Nm per rad. Do not copy them to a real motor: start low.

## Run

Needs Python with numpy, scipy, scikit-learn, matplotlib, Pillow, and gcc. The board programs need arm-none-eabi-gcc; the one that comes with the Arduino IDE is found by itself.

```
python -m unittest discover software/tests
python software/firmware/build.py
python software/ml/train.py
python software/ml/tune.py
python software/camouflage/pattern.py photo.jpg
```

`train.py` writes `core/rm_model.c`. The pattern tool uses an artificial scene when no photo is given.

## Fabric cover

Passive printed fabric for the base of the antenna turntable. `output/pattern_300mm.png` is a seamless 300 mm tile, `output/cover_cut.svg` the cutting drawing in real size, without seam allowance. The turning panel passes only 3.7 mm above the fabric, so the cover must be tight. It also holds heat: measure the temperature with the cover on.
