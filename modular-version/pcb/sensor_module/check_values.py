"""Recalculates the component values of module S from the makers' formulas and limits. Values are read from parts.py.
Sources: TI LM5164 (SNVSAU4D eq. 10, 15, 18, 24-26), TPS2116 (SLVSFG1A), ST VL53L5CX (DS13754), LSM6DSO, STM32H563 (table 28), OmniVision OV2640. Run: python check_values.py"""
import json, pathlib, re
from parts import P
HERE = pathlib.Path(__file__).parent
def val(ref):
    v = next(p[3] for p in P if p[0] == ref).split()[0]
    n, u = re.match(r"([\d.]+)([a-zA-Z]*)", v).groups()
    return float(n) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "k": 1e3, "": 1, "R": 1, "uH": 1e-6}[u]
VMIN, VNOM, VMAX = 18.0, 22.2, 25.2        # 6-cell battery
o, checks = {}, []
def ok(name, value, low, high, unit=""):
    checks.append((name, low <= value <= high)); o[name] = {"value": round(value, 3), "allowed": [low, high], "unit": unit}
# sensor supply
vout = 1.2 * (1 + val("R7") / val("R8")); fsw = 2500 * vout / (val("R6") / 1e3) * 1e3
ok("sensor supply", vout, 3.23, 3.37, "V"); ok("converter frequency", fsw / 1e3, 250, 350, "kHz")
ok("shortest on-time", vout / VMAX / fsw * 1e9, 100, 1e4, "ns")
ok("coil ripple", vout / (fsw * val("L1")) * (1 - vout / VNOM), .2, .5, "A")
rfb = 1 / (1 / val("R7") + 1 / val("R8")); ok("ripple capacitor", val("C5") * 1e12, 10 / (fsw * rfb) * 1e12, 1e4, "pF")
inj = lambda v: vout / (v * fsw) * (v - vout) / (val("R9") * val("C5")) * 1e3
ok("feedback ripple, nominal", inj(VNOM), 19, 25, "mV"); ok("feedback ripple, lowest input", inj(14.1), 12, 25, "mV")
ok("coupling capacitor", val("C6") * 1e12, 75e-6 / (3 * val("R7")) * 1e12, 300, "pF")
ok("converter starts at", 1.5 * (1 + val("R4") / val("R5")), 14, 16, "V")
# choice of the supply: reference 0.92 to 1.08 V, output 2 % low at worst
k = 1 + val("R10") / val("R11")
ok("switch-over, lowest", .92 * k, 2.6, 3.0, "V, controller still works"); ok("switch-over, highest", 1.08 * k, 2.6, vout * .98, "V, must stay below the sensor supply")
# currents in mA at 3.3 V: typical, highest
I = {"controller": (60, 118), "distance sensor": (95, 150), "camera 2.8 V": (36, 50), "camera 1.2 V": (35, 50), "CAN driver": (15, 60), "motion sensor": (.6, 1)}
typ, top = sum(v[0] for v in I.values()), sum(v[1] for v in I.values()); o["currents_ma"] = I
ok("highest total current", top, 0, 700, "mA of 1000")
ok("fuse load at the lowest battery", top / 1e3 * vout / .8 / VMIN, 0, .5, "A of a 1 A fuse")
ok("recognition supply, before V+", 30 + 60, 0, 100, "mA; controller slowed to 60 MHz (30 mA hot), CAN sending; sensors off")
ok("small supply heat", (5.1 - 3.3) * .09, 0, .3, "W")
# signals
ok("camera output high against controller input", .9 * 2.8 - .7 * 3.3, .1, 1, "V margin")
ok("controller output high at the camera", 3.3 - 2.8, 0, 1.0, "V above camera supply, limit +1 V")
ok("camera clock", 16, 6, 24, "MHz"); ok("crystal load", val("C23") / 2 * 1e12 + 4, 8, 10, "pF, 4 pF stray assumed")
ok("bus pull-up current", 3.3 / val("R16") * 1e3, 0, 3, "mA")
ok("current into the controller if EN touches V+", (VMAX - 3.6) / val("R2") * 1e3, 0, 5, "mA"); ok("power in that resistor", (VMAX - 3.6) ** 2 / val("R2") * 1e3, 0, 62.5, "mW")
ok("enable level from module P", 3.3 * val("R3") / (val("R3") + val("R2") + 10e3), .7 * 3.3, 3.3, "V at the controller")
# heat
LIM = json.loads((HERE / "../../calc/results.json").read_text())["heat_limit_w"]["S"]
ok("typical heat in the closed box", typ / 1e3 * vout / .8, 0, LIM, "W, 80 % converter efficiency assumed")
o["heat_at_highest_currents_w"] = round(top / 1e3 * vout / .8, 2)
(HERE / "check_values.json").write_text(json.dumps(o, indent=1) + "\n", encoding="utf-8")
for n, good in checks: print("ok  " if good else "FAIL", n, o[n]["value"], o[n]["unit"])
print("heat at the highest currents", o["heat_at_highest_currents_w"], "W, box limit", LIM); assert all(g for _, g in checks); print("all values inside their limits")
