"""Tests. The important ones prove that a bad design is rejected."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("simulation", "simulation/budget", "simulation/control", "scripts"):
    sys.path.insert(0, str(ROOT / folder))

import battery_sag_model as sag  # noqa: E402
import check_repo  # noqa: E402
import pid_fail_safe_sim as ctl  # noqa: E402
import powertrain as pt  # noqa: E402
import verify_budget as vb  # noqa: E402

P = pt.load_params()


def failed(rows, p=P):
    return [name for result, name, _ in vb.run_checks(rows, p) if result == "FAIL"]


def change(item, **new):
    rows = pt.load_budget()
    row = next(r for r in rows if r["item"].startswith(item))
    row.update(new)
    row["total_mass_g"] = row["qty"] * row["unit_mass_g"]
    return rows


# ---- mass budget
def test_budget_passes():
    assert failed(pt.load_budget()) == []


def test_overweight_fails():
    assert "Mass with wiring" in failed(change("Battery 6S", unit_mass_g=300.0))


def test_off_balance_fails():
    assert "Balance (CG from centre)" in failed(change("Battery 6S", y_mm=40.0))


def test_wrong_sum_fails():
    rows = pt.load_budget()
    rows[0]["total_mass_g"] += 1
    assert "Row arithmetic" in failed(rows)


def test_weak_motors_and_weak_esc_fail():
    p = json.loads(json.dumps(P))
    p["full_thrust_g"]["value"] = 500
    p["esc_continuous_a"]["value"] = 35
    names = failed(pt.load_budget(), p)
    assert "Thrust-to-weight, no motor limit" in names and "Speed controller margin" in names


def test_optional_board_is_not_counted():
    rows = pt.load_budget()
    assert pt.flying_mass_g(rows) == pytest.approx(pt.flying_mass_g([r for r in rows if r["group"] != "option"]))


def test_strict_mode_and_bad_file(tmp_path, capsys):
    assert vb.main([]) == 0
    assert vb.main(["--strict"]) == 1  # the known battery current warning
    text = (ROOT / "simulation/budget/mass_budget.csv").read_text(encoding="utf-8")
    (tmp_path / "bad.csv").write_text(text.replace("201.0", "heavy", 1), encoding="utf-8")
    assert vb.main(["--budget", str(tmp_path / "bad.csv")]) == 1


# ---- battery
def test_full_throttle_solution_is_consistent():
    q = pt.full_throttle(P, 1.0)
    assert q["pack_v"] == pytest.approx(6 * pt.ocv(P, 1.0) - q["current_a"] * pt.pack_resistance(P))


def test_discharge_uses_the_right_charge():
    r = sag.simulate(P, lambda t, v: 11.0)
    assert r[-1, 0] == pytest.approx(0.8 * 1.1 * 3600 / 11, rel=0.01)


def test_more_resistance_means_more_sag():
    assert pt.full_throttle(P, 0.5, r0_mohm=5)["cell_v"] < pt.full_throttle(P, 0.5, r0_mohm=2)["cell_v"]


# ---- control
def test_mixer_directions_and_limits():
    plant = ctl.Plant(0.69, (0.002, 0.002), 5.0)
    thrust, sat = ctl.mix(0.69 * pt.G, (0.05, -0.03), plant)
    assert not sat and thrust.sum() == pytest.approx(0.69 * pt.G)
    assert ctl.ARM * ctl.SX @ thrust == pytest.approx(0.05) and ctl.ARM * ctl.SY @ thrust == pytest.approx(-0.03)
    thrust, sat = ctl.mix(0.69 * pt.G, (3.0, 3.0), plant)
    assert sat and thrust.min() >= plant.t_min - 1e-9 and thrust.max() <= plant.t_max + 1e-9


def test_saturation_mode_reduces_the_angle():
    weak = ctl.Plant(0.69, (0.0021, 0.0019), 2.2)
    ask, calm = (lambda t: (0.0, 0.6)), (lambda t: (0.0, 0.0))
    free = ctl.attitude_sim(weak, ask, calm, 1.5, climb=1.35)
    held = ctl.attitude_sim(weak, ask, calm, 1.5, climb=1.35, fs=ctl.FailSafe())
    # 0.8 s is inside the first reduced phase (0.30 to 0.84 s)
    assert free[800, 2] == pytest.approx(0.6, rel=0.1) and held[800, 2] == pytest.approx(0.3, rel=0.1)


def test_motors_off_removes_thrust():
    plant = ctl.Plant(0.69, (0.0021, 0.0019), 5.8)
    calm = lambda t: (0.0, 0.0)  # noqa: E731
    log = ctl.attitude_sim(plant, calm, calm, 1.5, dead_motor=(0, 0.5), fs=ctl.FailSafe())
    assert log[-1, 5:9].max() < 0.01


def run(fs, seconds, **inputs):
    t0 = fs.__dict__.setdefault("clock", 0.0)
    for i in range(int(round(seconds / 0.01))):
        fs.update(t0 + i * 0.01, 0.01, **inputs)
    fs.__dict__["clock"] = t0 + seconds
    return fs.state


def test_radio_gap_and_loss():
    fs = ctl.FailSafe()
    assert run(fs, 0.5, rc_ok=False) is ctl.State.RC_HOLD
    assert run(fs, 0.1) is ctl.State.FLYING
    assert run(fs, 1.2, rc_ok=False) is ctl.State.LANDING
    assert run(fs, 1.0) is ctl.State.LANDING  # does not go back to flying
    assert run(fs, 0.1, touchdown=True) is ctl.State.MOTORS_OFF
    assert run(fs, 1.0) is ctl.State.MOTORS_OFF  # final


def test_landing_timer_stops_the_motors():
    fs = ctl.FailSafe()
    run(fs, 1.2, rc_ok=False)
    assert run(fs, 10.1, rc_ok=False) is ctl.State.MOTORS_OFF


def test_low_battery_and_burst():
    fs = ctl.FailSafe()
    assert run(fs, 1.0, cell_v=3.8) is ctl.State.FLYING
    assert run(fs, 0.8, cell_v=3.1) is ctl.State.FLYING
    assert run(fs, 6.0, cell_v=3.42) is ctl.State.LOW_BATTERY
    assert run(fs, 8.0, cell_v=3.2) is ctl.State.LANDING


def test_radio_loss_beats_saturation_and_warning():
    assert run(ctl.FailSafe(), 1.2, rc_ok=False, saturated=True, cell_v=3.4) is ctl.State.LANDING


def test_tilt_stops_the_motors_in_any_state():
    fs = ctl.FailSafe()
    run(fs, 1.2, rc_ok=False)
    assert run(fs, 0.02, tilt=math.radians(80)) is ctl.State.MOTORS_OFF


# ---- files
def test_mesh_check_finds_a_hole(tmp_path):
    good = ROOT / "cad/stl/leg_x4.stl"
    data = good.read_bytes()
    n = int.from_bytes(data[80:84], "little")
    broken = tmp_path / "broken.stl"
    broken.write_bytes(data[:80] + (n - 1).to_bytes(4, "little") + data[84:-50])
    assert check_repo.check_mesh(good) == []
    assert any("not closed" in m for m in check_repo.check_mesh(broken))


def test_fmea_check_finds_wrong_rpn(tmp_path):
    text = (ROOT / "docs/fmea.csv").read_text(encoding="utf-8")
    (tmp_path / "f.csv").write_text(text.replace(",270,", ",27,"), encoding="utf-8")
    assert any("F02" in m for m in check_repo.check_fmea(tmp_path / "f.csv"))


def compare(new, old, path=""):
    if isinstance(old, dict):
        assert new.keys() == old.keys(), path
        for k in old:
            compare(new[k], old[k], f"{path}/{k}")
    elif isinstance(old, list):
        assert len(new) == len(old), path
        for i, (a, b) in enumerate(zip(new, old)):
            compare(a, b, f"{path}/{i}")
    elif isinstance(old, float):
        assert np.isclose(new, old, rtol=0.01, atol=0.02), path
    else:
        assert new == old, path


@pytest.mark.parametrize("module, name", [(sag, "battery"), (ctl, "control")])
def test_saved_results_are_current(module, name, tmp_path):
    assert module.main(["--out", str(tmp_path)]) == 0
    old = json.loads((ROOT / f"simulation/results/{name}.json").read_text(encoding="utf-8"))
    compare(json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8")), old)
