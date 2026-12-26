#!/usr/bin/env python3
"""Check the mass budget, balance, thrust-to-weight and current margins.

    python scripts/verify_budget.py             fails (exit 1) if any check FAILs
    python scripts/verify_budget.py --strict    WARN also fails
    python scripts/verify_budget.py --budget my.csv

PASS means the *estimates* agree with the design rules in simulation/params.json.
It does not mean that hardware was tested.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulation"))
import powertrain as pt  # noqa: E402

COLUMNS = ["item", "group", "qty", "unit_mass_g", "total_mass_g", "x_mm", "y_mm", "z_mm", "status", "source"]
STATUSES = {"calculated", "vendor_claim", "assumed", "measured"}


def centre_of_gravity(rows):
    rows = [r for r in rows if r["group"] in pt.CORE_GROUPS + ("wiring",)]
    mass = sum(r["total_mass_g"] for r in rows)
    return [sum(r["total_mass_g"] * r[a] for r in rows) / mass for a in ("x_mm", "y_mm", "z_mm")]


def run_checks(rows, p):
    """Return a list of (result, name, detail). result is PASS, WARN or FAIL."""
    out = []

    def add(ok, name, detail, bad="FAIL"):
        out.append(("PASS" if ok else bad, name, detail))

    v = lambda name: pt.val(p, name)  # noqa: E731

    wrong = [r["item"] for r in rows if abs(r["qty"] * r["unit_mass_g"] - r["total_mass_g"]) > 0.02]
    add(not wrong, "Row arithmetic", "qty x unit mass = total" if not wrong else f"wrong in: {', '.join(wrong)}")
    known = pt.CORE_GROUPS + ("wiring", "option")
    odd = [r["item"] for r in rows if list(r) != COLUMNS or r["group"] not in known or r["status"] not in STATUSES
           or r["qty"] <= 0 or r["unit_mass_g"] <= 0 or not r["source"]]
    add(not odd, "Row format", "columns, groups, status and source" if not odd else f"wrong in: {', '.join(odd)}")

    core, full, tol = pt.flying_mass_g(rows, wiring=False), pt.flying_mass_g(rows), v("mass_tolerance_g")
    add(abs(core - v("mass_core_target_g")) <= tol, "Mass without wiring", f"{core:.0f} g, target {v('mass_core_target_g')} +/- {tol} g")
    add(abs(full - v("mass_full_target_g")) <= tol, "Mass with wiring", f"{full:.0f} g, target {v('mass_full_target_g')} +/- {tol} g")

    x, y, z = centre_of_gravity(rows)
    off = (x * x + y * y) ** 0.5
    add(off <= v("cg_limit_mm"), "Balance (CG from centre)", f"{off:.1f} mm (x {x:+.1f}, y {y:+.1f}, height {z:.0f}), limit {v('cg_limit_mm')} mm")

    half, fresh, cap = pt.full_throttle(p, 0.5), pt.full_throttle(p, 1.0, settled=False), pt.limited_throttle(p)
    add(half["thrust_g"] / full >= v("tw_min_uncapped"), "Thrust-to-weight, no motor limit",
        f"{half['thrust_g'] / full:.1f}:1 half charged, {fresh['thrust_g'] / full:.1f}:1 full, minimum {v('tw_min_uncapped')}:1")
    add(cap["thrust_g"] / full >= v("tw_min_capped"), f"Thrust-to-weight, {v('motor_limit'):.0%} motor limit",
        f"{cap['thrust_g'] / full:.1f}:1, minimum {v('tw_min_capped')}:1 (24 V bench data, sag not included)")

    # Highest full-throttle current of the vendor row and the bench curves.
    worst = max([v("full_current_a")] + [row[3] for c in p["bench_curves"].values() if isinstance(c, list) for row in c if isinstance(row, list)])
    margin = v("esc_continuous_a") / worst
    add(margin >= v("esc_margin_min"), "Speed controller margin", f"{margin:.2f}x at {worst} A per motor, minimum {v('esc_margin_min')}x")

    rated = v("c_rating") * v("capacity_ah")
    supply = 4 * v("full_current_a")
    add(cap["current_a"] <= rated, f"Battery current, {v('motor_limit'):.0%} motor limit", f"{cap['current_a']:.0f} A, rating {rated:.0f} A")
    # A known limit of this design. Reported as WARN so that it is never hidden.
    add(supply <= rated, "Battery current, no motor limit",
        f"{supply:.0f} A at {v('full_voltage_v')} V ({fresh['current_a']:.0f} A with modelled sag), rating {rated:.0f} A: keep the motor limit on", bad="WARN")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--budget", help="CSV file (default: simulation/budget/mass_budget.csv)")
    ap.add_argument("--params", help="JSON file (default: simulation/params.json)")
    ap.add_argument("--strict", action="store_true", help="treat WARN as FAIL")
    a = ap.parse_args(argv)
    try:
        results = run_checks(pt.load_budget(a.budget), pt.load_params(a.params))
    except (OSError, ValueError, KeyError) as err:
        print(f"FAIL  Could not read the input: {err}")
        return 1
    for result, name, detail in results:
        print(f"{result:<5} {name:<36} {detail}")
    bad = {"FAIL", "WARN"} if a.strict else {"FAIL"}
    failed = sum(r[0] in bad for r in results)
    print(f"\n{len(results)} checks, {failed} failed, {sum(r[0] == 'WARN' for r in results)} warnings. Estimates only, no hardware was tested.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
