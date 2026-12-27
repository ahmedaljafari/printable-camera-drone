"""Recalculates the component values of module P from the makers' formulas. Values are read from parts.py, so a change there is tested here.
Formulas: TI TPS2663 (SLVSE94G eq. 2, 5, 7), LM5164 (SNVSAU4D eq. 10, 15, 18, 24-26), TPS2553 (I_OS equations). Run: python check_values.py"""
import json, math, pathlib, re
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
# main switch
i_lim = 18 / (val("R2") / 1e3); ok("main switch limit", i_lim, 4.5, 5.2, "A")
o["limit range with 7 % tolerance"] = [round(i_lim * .93, 2), round(i_lim * 1.07, 2)]
ok("short peak for 25 ms", 2 * i_lim, 0, 10.5, "A")
ok("soft start", 20.8e3 * VMAX * val("C5") * 1e3, 20, 100, "ms")
ok("current sense at the 2x peak", 2 * i_lim * 1.07 * 27.9e-6 * val("R4"), 1.5, 3.3, "V")
ok("switch control pin during reset", 10e-6 * val("R3"), 0, .7, "V, off below 0.8")
ok("output-good level", 1.2 * (1 + val("R8") / val("R9")), 15.5, VMIN - .5, "V")
ok("battery sense at 34 V", 34 * val("R11") / (val("R10") + val("R11")), 2, 3.3, "V")
# 5 V supply
fsw = 5 * 2500 / (val("R16") / 1e3) * 1e3; ok("5 V converter frequency", fsw / 1e3, 250, 350, "kHz")
vout = 1.2 * (1 + val("R17") / val("R18")); ok("5 V output", vout, 4.9, 5.1, "V")
rip = vout / (fsw * val("L1")) * (1 - vout / VNOM); ok("coil ripple", rip, .3, .5, "A")
ok("coil saturation margin", 2.5 / 1.75, 1.2, 9, "x over the highest peak limit")
ok("ripple capacitor", val("C12") * 1e12, 10 / (fsw * 1 / (1 / val("R17") + 1 / val("R18"))) * 1e12, 1e4, "pF")
inj = lambda v: vout / (v * fsw) * (v - vout) / (val("R19") * val("C12")) * 1e3
ok("feedback ripple, nominal", inj(VNOM), 19, 25, "mV"); ok("feedback ripple, lowest input", inj(14.1), 12, 25, "mV")
ok("coupling capacitor", val("C13") * 1e12, 75e-6 / (3 * val("R17")) * 1e12, 150, "pF")
ok("converter starts at", 1.5 * (1 + val("R14") / val("R15")), 14, 16, "V")
# 5 V for the next module
r = val("R21") / 1e3; lo, hi = 25230 / r ** 1.016, 22980 / r ** .94
ok("recognition supply, lowest limit", lo, 100, 200, "mA"); ok("recognition supply, highest limit", hi, 100, 200, "mA")
# faults and clock
ok("current into the controller if EN touches V+", (VMAX - 3.6) / val("R26") * 1e3, 0, 5, "mA")
ok("power in that resistor", (VMAX - 3.6) ** 2 / val("R26") * 1e3, 0, 62.5, "mW")
ok("crystal load", val("C25") / 2 * 1e12 + 4, 8, 10, "pF, 4 pF stray assumed")
# heat: hot resistances; fuse and copper 15 mohm assumed; 0.35 W assumed for the supplies and controller
R_HOT, FIXED = .045 + .015 * 1.35 + .015, .35
box = json.loads((HERE / "../../calc/results.json").read_text())["heat_limit_w"]
LIM = box["P"]
heat = lambda i: i * i * R_HOT + FIXED
o["heat"] = {"at_5A_w": round(heat(5), 2), "closed_box_can_lose_w": LIM, "continuous_current_a": round(math.sqrt(max(0, LIM - FIXED) / R_HOT), 1), "switch_rise_at_5A_c": round(25 * .045 * 32.2), "note": "estimate; 32.2 C/W is the maker's figure for a test board, a smaller board is hotter"}
(HERE / "check_values.json").write_text(json.dumps(o, indent=1) + "\n", encoding="utf-8")
for n, good in checks: print("ok  " if good else "FAIL", n, o[n]["value"], o[n]["unit"])
print(o["heat"]); assert all(g for _, g in checks); print("all values inside their limits")
