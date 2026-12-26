#!/usr/bin/env python3
"""Voltage sag and hover time of the 6S 1100 mAh battery.

Model: resting voltage curve, a series resistance and one slow RC pair per cell.
Hover power comes from published thrust-stand data of similar motors, plus one
optimistic theoretical case. Nothing here was measured on this drone.

    python simulation/budget/battery_sag_model.py            writes results and plot
    python simulation/budget/battery_sag_model.py --out DIR
"""
import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no screen needed, so it also runs in CI
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import powertrain as pt  # noqa: E402

RESERVE = 0.20  # land with 20 % charge left
MIXED_FACTOR = 1.3  # assumed: gentle flying uses 30 % more power than hover
CASES = ("low", "nominal", "optimistic")


def simulate(p, load, dt=0.25, soc=1.0, t_max=1800.0):
    """Discharge until the reserve or the landing voltage is reached.

    load(t, pack_voltage) returns pack current in ampere.
    """
    cells, cap = pt.val(p, "cells"), pt.val(p, "capacity_ah") * 3600
    r0 = pt.pack_resistance(p, settled=False)
    r1, tau = cells * pt.val(p, "cell_r1_mohm") / 1000, pt.val(p, "cell_tau_s")
    slow, volts, t, rows = 0.0, cells * pt.ocv(p, soc), 0.0, []
    while t < t_max and soc > RESERVE:
        amps = load(t, volts)
        slow += dt / tau * (amps * r1 - slow)
        volts = cells * pt.ocv(p, soc) - amps * r0 - slow
        rows.append((t, volts, amps, soc))
        if volts / cells < pt.val(p, "cell_land_v"):
            break
        soc -= amps * dt / cap
        t += dt
    return np.array(rows)


def sag_points(p):
    """Loaded cell voltage at useful operating points."""
    mass = pt.flying_mass_g(pt.load_budget())
    out = {}
    for name, soc in (("full", 1.0), ("half", 0.5)):
        volts_open = pt.val(p, "cells") * pt.ocv(p, soc)
        res = pt.pack_resistance(p)
        watts = pt.hover_power_w(p, mass, "nominal")
        volts = (volts_open + math.sqrt(volts_open**2 - 4 * res * watts)) / 2
        out[f"hover_{name}"] = {"current_a": watts / volts, "cell_v": volts / 6, "sag_v": volts_open - volts}
        amps = pt.limited_throttle(p)["current_a"]
        out[f"limited_burst_{name}"] = {"current_a": amps, "cell_v": (volts_open - amps * res) / 6, "sag_v": amps * res}
        full = pt.full_throttle(p, soc, settled=False)
        out[f"unlimited_burst_{name}"] = {"current_a": full["current_a"], "cell_v": full["cell_v"], "sag_v": volts_open - full["pack_v"]}
    # weak or cold pack: highest resistance of the assumed range
    weak = pt.full_throttle(p, 0.5, settled=False, r0_mohm=p["cell_r0_mohm"]["high"])
    out["unlimited_burst_half_weak_pack"] = {"current_a": weak["current_a"], "cell_v": weak["cell_v"], "sag_v": 6 * pt.ocv(p, 0.5) - weak["pack_v"]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=pt.ROOT / "simulation/results")
    a = ap.parse_args(argv)
    p = pt.load_params()
    mass = pt.flying_mass_g(pt.load_budget())

    endurance, runs = {}, {}
    for case in CASES:
        watts = pt.hover_power_w(p, mass, case)
        runs[case] = simulate(p, lambda t, v, w=watts: w / v)
        minutes = runs[case][-1, 0] / 60
        endurance[case] = {"hover_w": watts, "g_per_w": mass / watts, "hover_min": minutes, "gentle_flight_min": minutes / MIXED_FACTOR}
    points = sag_points(p)

    claim = pt.val(p, "claimed_hover_min")
    result = {
        "note": "Model output, not measurements.", "mass_g": mass, "reserve": RESERVE,
        "endurance": endurance, "sag": points,
        "claim_min": claim, "claim_supported_by_bench_data": endurance["nominal"]["hover_min"] >= claim[0],
    }
    rounded = json.loads(json.dumps(result, default=lambda o: o.item()), parse_float=lambda s: round(float(s), 3))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "battery.json").write_text(json.dumps(rounded, indent=2) + "\n", encoding="utf-8", newline="\n")

    # ---- plot
    colour = {"low": "#c2410c", "nominal": "#1f6f78", "optimistic": "#7b8794"}
    label = {"low": "Weaker motor data", "nominal": "Better motor data", "optimistic": "Best case, theory"}
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for case, r in runs.items():
        ax[0].plot(r[:, 0] / 60, r[:, 1] / 6, color=colour[case], lw=2, label=label[case])
    ax[0].axhline(pt.val(p, "cell_warn_v"), color="#555", ls="--", lw=1)
    ax[0].text(0.1, pt.val(p, "cell_warn_v") + 0.01, "warning 3.5 V", color="#555")
    ax[0].set(title="Hover until 20 % charge is left", xlabel="Time (min)", ylabel="Cell voltage (V)")
    ax[0].legend(frameon=False)

    amps = np.linspace(0, 140, 60)
    for soc, style in ((1.0, "-"), (0.5, "--")):
        ax[1].plot(amps, pt.ocv(p, soc) - amps * pt.pack_resistance(p, False) / 6, style, color="#1f6f78", lw=2, label=f"{soc:.0%} charged")
    for name, text in (("hover_full", "hover"), ("limited_burst_full", "50 % limit"), ("unlimited_burst_full", "no limit")):
        q = points[name]
        y = pt.ocv(p, 1.0) - q["current_a"] * pt.pack_resistance(p, False) / 6
        ax[1].plot(q["current_a"], y, "o", color="#c2410c")
        ax[1].annotate(text, (q["current_a"], y), textcoords="offset points", xytext=(-8, -16) if text == "no limit" else (-4, 9), ha="right" if text == "no limit" else "left")
    ax[1].axvline(pt.val(p, "c_rating") * pt.val(p, "capacity_ah"), color="#555", ls=":", lw=1)
    ax[1].text(131, 4.12, "132 A rating", rotation=90, ha="right", va="top", color="#555")
    ax[1].set(title="Short bursts", xlabel="Pack current (A)", ylabel="Cell voltage (V)", ylim=(3.2, 4.3))
    ax[1].legend(frameon=False, loc="lower left")

    ax[2].axvspan(*claim, color="#f0713a", alpha=0.18, lw=0)
    ax[2].text(sum(claim) / 2, 2.62, "earlier claim", ha="center", color="#8a3413")
    for i, case in enumerate(CASES):
        m = endurance[case]["hover_min"]
        ax[2].barh(i, m, color=colour[case], height=0.55)
        ax[2].text(m + 0.15, i, f"{m:.1f} min", va="center")
    ax[2].set(title="Hover time", xlabel="Minutes", yticks=range(3), yticklabels=[label[c] for c in CASES], xlim=(0, 14), ylim=(-0.5, 2.85))
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
    fig.suptitle("6S 1100 mAh battery model: estimates, not measured", fontsize=13)
    fig.savefig(a.out / "battery_sag.png", dpi=130)

    for case in CASES:
        e = endurance[case]
        print(f"{case:<11} {e['hover_w']:5.0f} W  {e['g_per_w']:.1f} g/W  hover {e['hover_min']:4.1f} min  gentle flight {e['gentle_flight_min']:4.1f} min")
    for name, q in points.items():
        print(f"{name:<32} {q['current_a']:6.1f} A  {q['cell_v']:.2f} V per cell  sag {q['sag_v']:.2f} V")
    if not result["claim_supported_by_bench_data"]:
        print(f"NOTE  The earlier {claim[0]} to {claim[1]} min hover claim is not supported by the bench-data cases.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
