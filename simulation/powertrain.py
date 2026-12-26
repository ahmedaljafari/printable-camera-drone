"""Shared battery, motor and propeller model.

Everything here is a simple engineering estimate. No part of it has been
compared with the real drone, because the drone has not been built.
"""
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
G = 9.80665          # m/s^2
RHO = 1.225          # kg/m^3, sea level, 15 C
CORE_GROUPS = ("frame", "propulsion", "electronics", "power", "hardware")


def load_params(path=None):
    return json.loads(Path(path or ROOT / "simulation/params.json").read_text(encoding="utf-8"))


def val(p, name):
    return p[name]["value"]


def load_budget(path=None):
    """Read the mass budget. Numbers become floats; bad rows raise ValueError."""
    path = Path(path or ROOT / "simulation/budget/mass_budget.csv")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for n, row in enumerate(rows, start=2):
        for key in ("qty", "unit_mass_g", "total_mass_g", "x_mm", "y_mm", "z_mm"):
            try:
                row[key] = float(row[key])
            except (TypeError, ValueError, KeyError) as err:
                raise ValueError(f"{path.name} line {n}: bad or missing {key}") from err
            if not math.isfinite(row[key]):
                raise ValueError(f"{path.name} line {n}: {key} is not a finite number")
    return rows


def flying_mass_g(rows, wiring=True):
    """Total mass. Optional parts are never counted."""
    groups = CORE_GROUPS + (("wiring",) if wiring else ())
    return sum(r["total_mass_g"] for r in rows if r["group"] in groups)


def ocv(p, soc):
    """Resting voltage of one cell at a state of charge from 0 to 1."""
    pts = np.array(p["ocv_curve"]["points"])
    return float(np.interp(soc, pts[:, 0], pts[:, 1]))


def pack_resistance(p, settled=True, r0_mohm=None):
    """Pack plus wiring resistance in ohm. settled=True adds the slow RC part."""
    cell = r0_mohm if r0_mohm is not None else val(p, "cell_r0_mohm")
    if settled:
        cell += val(p, "cell_r1_mohm")
    return (val(p, "cells") * cell + val(p, "wiring_r_mohm")) / 1000


def full_throttle(p, soc, settled=True, r0_mohm=None):
    """Solve battery and motors together at full throttle, with no motor limit.

    Propeller speed follows voltage, and torque and thrust follow speed squared,
    so current and thrust are both scaled with V^2 from the vendor row.
    """
    volts_open = val(p, "cells") * ocv(p, soc)
    res = pack_resistance(p, settled, r0_mohm)
    k = 4 * val(p, "full_current_a") / val(p, "full_voltage_v") ** 2
    # k R V^2 + V - Voc = 0
    volts = (-1 + math.sqrt(1 + 4 * k * res * volts_open)) / (2 * k * res)
    amps = k * volts**2
    thrust = 4 * val(p, "full_thrust_g") * (volts / val(p, "full_voltage_v")) ** 2
    return {"pack_v": volts, "cell_v": volts / val(p, "cells"), "current_a": amps, "thrust_g": thrust}


def limited_throttle(p):
    """Worst (lowest) thrust and highest current of the bench curves at the motor limit."""
    pct = 100 * val(p, "motor_limit")
    out = []
    for name in ("dys_storm_gemfan_5149", "tmotor_f60_hq_5x4.3x3"):
        c = np.array(p["bench_curves"][name], dtype=float)
        out.append((np.interp(pct, c[:, 0], c[:, 1]), np.interp(pct, c[:, 0], c[:, 3])))
    return {"thrust_g": 4 * min(o[0] for o in out), "current_a": 4 * max(o[1] for o in out)}


def hover_power_w(p, mass_g, case):
    """Electrical power to hover, all motors plus avionics.

    'low' and 'nominal' read published thrust-stand curves of similar motors.
    'optimistic' uses ideal momentum theory and a generous efficiency.
    """
    each = mass_g / 4
    if case == "optimistic":
        newton = each / 1000 * G
        ideal = newton**1.5 / math.sqrt(2 * RHO * math.pi * val(p, "prop_radius_m") ** 2)
        motor = ideal / val(p, "optimistic_efficiency")
    else:
        name = {"low": "dys_storm_gemfan_5149", "nominal": "tmotor_f60_hq_5x4.3x3"}[case]
        c = np.array(p["bench_curves"][name], dtype=float)
        motor = float(np.interp(each, c[:, 1], c[:, 2]))
    return 4 * motor + val(p, "avionics_w")
