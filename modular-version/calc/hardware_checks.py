"""Hand calculations for the module family. Estimates only: nothing was built or measured.

Run: python calc/hardware_checks.py   (uses the first drone in the folder above)
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
DRONE = HERE.parents[1]
sys.path[:0] = [str(DRONE / "simulation"), str(DRONE / "simulation/budget")]
import powertrain as pt
import battery_sag_model as bat

cad = json.loads((HERE.parent / "cad/check_report.json").read_text())
vol = {k: v["cm3"] for k, v in cad["parts"].items()}
G, out = 9.80665, {}

# --- 1. mass on the drone (PETG 1.27 g/cm3; thin shells print almost solid: 0.9 assumed)
shell = lambda n: vol[n] * 1.27 * 0.9
LEG_FILL = 7.2 / (33*7*16 + 14*24*16) * 1000           # g/cm3, taken from the first leg in the drone's mass budget
m = {"dock with contacts": shell("dock_x1") + 5, "power module": shell("lid_x3") + shell("shell_power") + 17,      # boards: assumed
     "sensor module": shell("lid_x3") + shell("shell_sensor") + 15, "lock screw and wires": 5, "longer deck posts and screw caps": 1.5,
     "taller legs, extra": 4 * (vol["drone_leg_tall_x4"] * LEG_FILL - 7.2)}
p, base = pt.load_params(), pt.flying_mass_g(pt.load_budget())
tot = base + sum(m.values())
out["mass_g"] = {**{k: round(v, 1) for k, v in m.items()}, "added": round(tot - base), "before": round(base), "after": round(tot)}

# --- 2. hover time and lift with the drone's own model
def hover(mass, extra_w, case):
    w = pt.hover_power_w(p, mass, case) + extra_w
    return bat.simulate(p, lambda t, v: w / v)[-1, 0] / 60
out["hover_min"] = {"before": [round(hover(base, 0, c), 1) for c in ("low", "nominal")], "after": [round(hover(tot, 3, c), 1) for c in ("low", "nominal")]}
out["thrust_to_weight_limited"] = {"before": round(pt.limited_throttle(p)["thrust_g"] / base, 2), "after": round(pt.limited_throttle(p)["thrust_g"] / tot, 2)}

# --- 3. taller leg against the first leg (side knock, 120 N), scaled from the first CAD stress result of 1.7
mod = lambda width, thick: width * thick**2 / 6
ratio = (mod(17, 20) / mod(14, 16)) / ((45 - 7) / (31 - 7))
out["leg_side_margin"] = {"first": 1.7, "taller_scaled": round(1.7 * ratio, 2), "note": "The arm and its bolts see 1.6 x more twisting. Not checked."}

# --- 4. connector: 2 supply pins, 9 A maker rating in free air, 2.5 A used per pin (the switch in module P limits at 5 A)
out["connector"] = {"limit_a": 5, "limit_w_at_22V": round(5 * 22.2), "share_of_rating": round(2.5 / 9, 2)}

# --- 5. dovetail: heaviest stack (power + actuation, 120 g assumed) with a 20 g shock
f = 0.120 * 20 * G
area = 2 * 46 * 3.0                                      # mm2, both 45 degree flanks sheared along the slot
out["dovetail"] = {"load_n": round(f, 1), "shear_mpa": round(f / area, 3), "allowed_mpa": 8, "margin": round(8 / (f / area)), "note": "8 MPa across printed layers is assumed. Wear and vibration not covered."}

# --- 6. heat in a closed box, natural air: h = 10 W/m2K assumed, 35 C outside, 60 C inside allowed (PETG)
for name, h in (("P", 16), ("S", 14), ("A", 16)):
    a = (50 * 50 + 4 * 50 * h) * 1e-6
    out.setdefault("heat_limit_w", {})[name] = round(10 * a * 25, 2)

# --- 7. antenna turntable: 150 x 150 mm panel, wind pushes 1/4 width off centre (worst case, assumed)
T = 1.8 * G / 100                                       # N m, lower catalogue value 1800 g cm of the GM5208
wind = lambda v: 0.5 * 1.225 * v**2 * 1.3 * 0.15**2 * 0.15 / 4
out["turntable"] = {"motor_nm": round(T, 3), "wind_10ms_nm": round(wind(10), 3), "margin_10ms": round(T / wind(10), 1),
                    "max_wind_ms_margin_1_5": round(10 * math.sqrt(T / 1.5 / wind(10)), 1)}
# --- 8. robot joint, link level: 50 g load at 120 mm
link = shell("joint_link") / 1000 * G * 0.060
need = link + 0.050 * G * 0.120
out["joint"] = {"needed_nm": round(need, 3), "motor_nm": round(T, 3), "margin": round(T / need, 1), "max_load_g_margin_1_5": round((T / 1.5 - link) / G / 0.120 * 1000)}
# --- 9. most the turning motor can draw: supply / winding resistance (15.2 ohm listing)
out["motor_max"] = {"amps_at_25V": round(25.2 / 15.2, 2), "watts": round(25.2**2 / 15.2)}

(HERE / "results.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1, default=float))
# rules that must hold
assert out["thrust_to_weight_limited"]["after"] >= 2 and out["leg_side_margin"]["taller_scaled"] >= 1.5
assert out["turntable"]["margin_10ms"] >= 1.5 and out["joint"]["margin"] >= 1.5
assert not any(a["overlaps"] for a in cad["assemblies"].values()) and cad["slide_out_collisions"] == 0 and cad["ground_clearance_mm"] >= 5
assert cad["reversed_module_stops_mm_before_home"] > 8      # pads are 8 mm long, so a reversed module makes no contact
print("all rules hold")
