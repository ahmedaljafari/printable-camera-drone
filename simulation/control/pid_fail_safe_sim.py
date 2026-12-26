#!/usr/bin/env python3
"""Roll and pitch control, gust rejection and fail-safe logic, simulated.

This is a design model, not flight firmware. Do not load these gains into a
flight controller: the inertia, motor lag and gust size are estimates.

    python simulation/control/pid_fail_safe_sim.py           writes results and plots
    python simulation/control/pid_fail_safe_sim.py --check   also fails if a target is missed

Axes follow the CAD: X right-left, front of the drone = -Y, Z up.
Pitch turns about X, roll turns about Y. Yaw is not modelled.
"""
import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import powertrain as pt  # noqa: E402

DT = 0.001  # s
ARM = 0.080  # m, motor offset along each axis
SAT_ANGLE, SAT_CLIMB = 0.5, 0.9  # what is left of the requests in SATURATED
# Motor order: front_left, front_right, rear_left, rear_right
# Torque sign of each motor's thrust: r x F with F along +Z gives (y, -x).
SX = np.array([-1, -1, 1, 1.0])   # pitch, from y of each motor
SY = np.array([-1, 1, -1, 1.0])   # roll, from -x of each motor (front_left is at +X)


@dataclass
class Gains:
    """Assumed starting values for the simulation only (SI units)."""
    angle_p: float = 6.0       # 1/s
    rate_p: float = 0.055      # N m per rad/s
    rate_i: float = 0.18       # N m per rad
    rate_d: float = 0.0009     # N m per rad/s^2
    rate_max: float = math.radians(300)


@dataclass
class Plant:
    mass: float
    inertia: tuple            # (pitch, roll) kg m^2
    t_max: float              # N per motor, with the motor limit
    t_min: float = 0.25       # N per motor at idle, assumed
    tau: float = 0.030        # s, motor and propeller lag, assumed
    delay: float = 0.004      # s, gyro filter and loop delay, assumed


def mix(total, torque, plant):
    """Share thrust and torque over four motors. Returns (thrusts, saturated).

    When a motor would leave its range, total thrust is shifted first and only
    then is the torque request scaled down. This keeps attitude control longest.
    """
    delta = (SX * torque[0] + SY * torque[1]) / (4 * ARM)
    span, room = np.ptp(delta), plant.t_max - plant.t_min
    scaled = span > room
    if scaled:
        delta = delta * room / span
    base = np.clip(total / 4, plant.t_min - delta.min(), plant.t_max - delta.max())
    return base + delta, bool(scaled or abs(base - total / 4) > 1e-9)


def attitude_sim(plant, target, gust, t_end, gains=None, dead_motor=None, climb=1.0, fs=None):
    """Simulate both axes. target(t) in rad and gust(t) in N m return (pitch, roll).

    dead_motor = (index, time) stops one motor. climb scales total thrust (1 = hover).
    fs is an optional FailSafe that acts inside the loop: SATURATED reduces the
    angle and climb requests, MOTORS_OFF stops all motors.
    """
    g = gains or Gains()
    n, lag = int(round(t_end / DT)), int(round(plant.delay / DT))
    inertia = np.array(plant.inertia)
    ang, rate, integ = np.zeros(2), np.zeros(2), np.zeros(2)
    thrust = np.full(4, plant.mass * pt.G / 4)
    old = [np.zeros(2)] * (lag + 1)          # delayed gyro samples
    last, d_filt = np.zeros(2), np.zeros(2)
    log, sat, off = np.zeros((n, 10)), False, False
    for i in range(n):
        t = i * DT
        seen = old[0]
        ask, total = np.asarray(target(t)), climb * plant.mass * pt.G
        if fs:
            state = fs.update(t, DT, saturated=sat, tilt=float(np.hypot(*ang)))
            off = state is State.MOTORS_OFF
            if state is State.SATURATED:
                ask, total = ask * SAT_ANGLE, total * SAT_CLIMB
        want_rate = np.clip(g.angle_p * (ask - ang), -g.rate_max, g.rate_max)
        err = want_rate - seen
        d_filt += DT / 0.004 * ((seen - last) / DT - d_filt)  # D on measurement, filtered at 40 Hz
        last = seen
        torque = g.rate_p * err + integ - g.rate_d * d_filt
        cmd, sat = mix(total, torque, plant)
        if not sat:                          # anti-windup: hold the integral while saturated
            integ = np.clip(integ + g.rate_i * err * DT, -0.15, 0.15)
        if off:
            cmd = np.zeros(4)
        thrust = thrust + DT / plant.tau * (cmd - thrust)
        if dead_motor and t >= dead_motor[1]:
            thrust[dead_motor[0]] = 0.0
        real = ARM * np.array([SX @ thrust, SY @ thrust]) + np.asarray(gust(t))
        rate = rate + real / inertia * DT
        ang = ang + rate * DT
        old = old[1:] + [rate]
        log[i] = [t, *ang, *rate, *thrust, sat]
    return log


# ---------------------------------------------------------------- fail-safe
class State(str, Enum):
    FLYING = "FLYING"
    LOW_BATTERY = "LOW_BATTERY"      # pilot warned, still in control
    SATURATED = "SATURATED"          # angle and climb requests reduced
    RC_HOLD = "RC_HOLD"              # link just lost: level, hold throttle
    LANDING = "LANDING"              # level, throttle slightly below hover
    MOTORS_OFF = "MOTORS_OFF"        # latched until power is removed


@dataclass
class FailSafe:
    """State machine. MOTORS_OFF is final. LANDING never returns to FLYING.

    There is no GPS or height sensor in this design, so LANDING is an open-loop
    descent. It ends after land_timeout, or earlier if touchdown is reported.
    The design has NO touchdown sensor. A real build would have to detect the
    landing from the motion sensor, and that is not modelled.
    """
    warn_v: float = 3.5
    land_v: float = 3.3
    volt_tau: float = 1.0        # s, voltage filter, so short bursts do not trigger
    volt_hold: float = 2.0       # s below the limit before acting
    rc_guard: float = 1.0        # s in RC_HOLD before landing
    sat_window: float = 0.3      # s of steady saturation before reducing requests
    sat_clear: float = 0.5       # s without saturation before giving them back
    tilt_off: float = math.radians(75)
    land_timeout: float = 10.0   # s
    state: State = State.FLYING
    log: list = field(default_factory=list)
    _v: float = None
    _t: dict = field(default_factory=dict)

    def _for(self, name, active, dt):
        """Seconds for which a condition has been true without a break."""
        self._t[name] = self._t.get(name, 0.0) + dt if active else 0.0
        return self._t[name]

    def _go(self, t, state, why):
        if state != self.state:
            self.state = state
            self.log.append((round(t, 3), state.value, why))

    def update(self, t, dt, rc_ok=True, cell_v=4.0, saturated=False, tilt=0.0, touchdown=False):
        if self.state is State.MOTORS_OFF:
            return self.state
        self._v = cell_v if self._v is None else self._v + dt / self.volt_tau * (cell_v - self._v)
        low = self._for("low", self._v < self.land_v, dt) >= self.volt_hold
        warn = self._for("warn", self._v < self.warn_v, dt) >= self.volt_hold
        lost = self._for("rc", not rc_ok, dt)
        sat = self._for("sat", saturated, dt) >= self.sat_window
        clear = self._for("clear", not saturated, dt)
        sat = sat or (self.state is State.SATURATED and clear < self.sat_clear)

        if abs(tilt) > self.tilt_off:                 # 1. control is gone
            self._go(t, State.MOTORS_OFF, "tilt limit")
        elif self.state is State.LANDING:             # 2. finish the landing
            if touchdown:
                self._go(t, State.MOTORS_OFF, "touchdown")
            elif self._for("land", True, dt) >= self.land_timeout:
                self._go(t, State.MOTORS_OFF, "landing timer")
        elif low:                                     # 3. battery nearly empty
            self._go(t, State.LANDING, "cell voltage")
        elif lost >= self.rc_guard:                   # 4. link lost for good
            self._go(t, State.LANDING, "radio lost")
        elif lost > 0:
            self._go(t, State.RC_HOLD, "radio gap")
        elif sat:
            self._go(t, State.SATURATED, "motors at limit")
        elif warn:
            self._go(t, State.LOW_BATTERY, "cell voltage")
        else:
            self._go(t, State.FLYING, "normal")
        return self.state


def descent_sim(p, mass, height, rc_ok, cell_v, t_end=30.0, throttle=0.90, damping=0.4, touch_sensor=False):
    """Height during the fail-safe. damping is rotor inflow damping (N s/m), assumed."""
    fs, z, w, dt, rows, hit = FailSafe(), height, 0.0, 0.005, [], None
    hover = mass * pt.G
    for i in range(int(t_end / dt)):
        t = i * dt
        s = fs.update(t, dt, rc_ok=rc_ok(t), cell_v=cell_v(t), touchdown=touch_sensor and z <= 0)
        if s is State.MOTORS_OFF:
            lift = 0.0
        elif s is State.LANDING:
            lift = throttle * hover - damping * w
        else:  # pilot or held throttle keeps the height
            lift = hover - damping * w
        w += (lift / mass - pt.G - 0.5 * pt.RHO * 0.02 * w * abs(w) / mass) * dt
        z += w * dt
        if z <= 0:
            hit = hit or -w
            z, w = 0.0, 0.0
        rows.append((t, z, w))
    return np.array(rows), fs, hit


def step_metrics(t, y, goal, t0):
    m = t >= t0
    t, y = t[m] - t0, y[m] / goal
    outside = np.where(np.abs(y - 1) > 0.05)[0]
    return {"rise_ms": 1000 * (t[np.argmax(y >= 0.9)] - t[np.argmax(y >= 0.1)]),
            "overshoot_pct": max(0.0, 100 * (y.max() - 1)), "settle_ms": 1000 * t[min(outside[-1] + 1, len(t) - 1)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=pt.ROOT / "simulation/results")
    ap.add_argument("--check", action="store_true", help="exit 1 if a target is missed")
    a = ap.parse_args(argv)
    p = pt.load_params()
    mass = pt.flying_mass_g(pt.load_budget()) / 1000
    plant = Plant(mass, (pt.val(p, "inertia_pitch_kgm2"), pt.val(p, "inertia_roll_kgm2")),
                  pt.limited_throttle(p)["thrust_g"] / 4000 * pt.G)
    calm, goal = (lambda t: (0.0, 0.0)), math.radians(20)
    res = {"note": "Design model, not measurements."}

    # 1. steps: pitch at 0.1 s, roll at 1.1 s
    step = attitude_sim(plant, lambda t: (goal * (t >= 0.1), goal * (t >= 1.1)), calm, 2.2)
    res["step_pitch"] = step_metrics(step[:1100, 0], step[:1100, 1], goal, 0.1)
    res["step_roll"] = step_metrics(step[:, 0], step[:, 2], goal, 1.1)

    # 2. gust: 0.08 N m for 0.25 s on roll plus smooth random turbulence (assumed sizes, fixed seed)
    rng, noise = np.random.default_rng(7), np.zeros((2500, 2))
    for i in range(1, 2500):
        noise[i] = noise[i - 1] * (1 - DT / 0.1) + rng.normal(0, 0.012 * math.sqrt(2 * DT / 0.1), 2)
    gust = attitude_sim(plant, calm, lambda t: noise[min(int(round(t / DT)), 2499)] + (0, 0.08 * (0.5 <= t < 0.75)), 2.5)
    roll = np.degrees(gust[:, 2])
    late = np.where((np.abs(roll) > 4) & (gust[:, 0] > 0.5))[0]
    res["gust"] = {"peak_deg": float(np.abs(roll).max()), "back_within_4deg_ms": 1000 * float(gust[late[-1], 0] - 0.75) if len(late) else 0.0}

    # 3. does it still work if the estimates are wrong?
    worst = 0.0
    for j in (0.75, 1.0, 1.25):
        for tau in (0.020, 0.030, 0.045):
            q = Plant(mass, tuple(j * x for x in plant.inertia), plant.t_max, tau=tau)
            s = attitude_sim(q, lambda t: (goal * (t >= 0.1), 0.0), calm, 1.2)
            m = step_metrics(s[:, 0], s[:, 1], goal, 0.1)
            worst = max(worst, m["overshoot_pct"])
    res["robustness"] = {"inertia": "+/- 25 %", "motor_lag_ms": [20, 45], "worst_overshoot_pct": worst}

    # 4. fail-safe cases
    ok, good, cases = (lambda t: True), (lambda t: 3.8), {}
    cases["radio_gap_0.5_s"] = descent_sim(p, mass, 5, lambda t: not 2 <= t < 2.5, good)
    cases["radio_lost"] = descent_sim(p, mass, 5, lambda t: t < 2, good)
    cases["burst_sag_0.8_s"] = descent_sim(p, mass, 5, ok, lambda t: 3.15 if 2 <= t < 2.8 else 3.8)
    cases["battery_empty"] = descent_sim(p, mass, 5, ok, lambda t: 3.7 - 0.04 * t)
    cases["radio_lost_with_touchdown_detection"] = descent_sim(p, mass, 5, lambda t: t < 2, good, touch_sensor=True)
    res["failsafe"] = {k: {"events": v[1].log, "final": v[1].state.value, "touchdown_m_s": v[2]} for k, v in cases.items()}
    trace, lost, _ = cases["radio_lost"]
    res["motors_run_on_ground_s"] = lost.log[-1][0] - float(trace[np.argmax(trace[:, 1] <= 0), 0])
    speeds = [descent_sim(p, mass, 5, lambda t: t < 2, good, damping=d)[2] for d in (0.6, 0.2)]
    res["landing_speed_range_m_s"] = speeds
    res["landing_timer_height_m"] = min(speeds) * FailSafe().land_timeout

    # one motor stops: this airframe cannot stay level
    fs = FailSafe()
    dead = attitude_sim(plant, calm, calm, 1.5, dead_motor=(0, 0.5), fs=fs)
    off = fs.log[-1][0] if fs.state is State.MOTORS_OFF else None
    res["motor_loss"] = {"events": fs.log, "motors_off_after_ms": 1000 * (off - 0.5) if off else None}

    # weak battery (2.2 N per motor) and a 40 degree roll request. First a hard climb with a
    # moderate side load, then a sudden strong side load that this drone cannot hold.
    weak = Plant(mass, plant.inertia, 2.2)
    for key, load, climb in (("saturation", 0.10, 1.35), ("saturation_beyond_limit", 0.25, 1.10)):
        fs = FailSafe()
        run = attitude_sim(weak, lambda t: (0.0, math.radians(40) * (t >= 0.5)), lambda t, q=load: (0.0, q * (0.8 <= t < 1.8)), 4.0, climb=climb, fs=fs)
        res[key] = {"side_load_nm": load, "events": fs.log, "final": fs.state.value}
        if fs.state is not State.MOTORS_OFF:
            res[key].update(asked_deg=40, peak_deg=float(np.degrees(run[:, 2].max())), end_deg=float(np.degrees(run[-1, 2])))

    targets = {
        "Step overshoot at most 15 %": max(res["step_pitch"]["overshoot_pct"], res["step_roll"]["overshoot_pct"]) <= 15,
        "Step settles within 700 ms": max(res["step_pitch"]["settle_ms"], res["step_roll"]["settle_ms"]) <= 700,
        "Gust moves roll less than 15 deg": res["gust"]["peak_deg"] < 15,
        "Overshoot at most 30 % with wrong estimates": worst <= 30,
        "Short radio gap returns to FLYING": res["failsafe"]["radio_gap_0.5_s"]["final"] == "FLYING",
        "Radio loss ends with motors off": res["failsafe"]["radio_lost"]["final"] == "MOTORS_OFF",
        "Short burst sag does not start a landing": res["failsafe"]["burst_sag_0.8_s"]["events"] == [],
        "Empty battery ends with motors off": res["failsafe"]["battery_empty"]["final"] == "MOTORS_OFF",
        "Saturation is seen and the drone stays upright": "SATURATED" in [e[1] for e in res["saturation"]["events"]] and res["saturation"]["final"] != "MOTORS_OFF",
        "Motor loss stops the motors within 1 s": off is not None and off < 1.5,
    }
    res["targets"] = targets
    a.out.mkdir(parents=True, exist_ok=True)
    clean = json.loads(json.dumps(res, default=lambda o: o.item()), parse_float=lambda s: round(float(s), 3))
    (a.out / "control.json").write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8", newline="\n")

    # ---- plots
    teal, orange, grey = "#1f6f78", "#c2410c", "#7b8794"
    fig, ax = plt.subplots(2, 2, figsize=(13, 8), constrained_layout=True)
    x = ax[0, 0]
    x.plot(step[:, 0], 20 * (step[:, 0] >= 0.1), color=grey, ls="--", lw=1, label="Request")
    x.plot(step[:, 0], 20 * (step[:, 0] >= 1.1), color=grey, ls="--", lw=1)
    x.plot(step[:, 0], np.degrees(step[:, 1]), color=teal, lw=2, label="Pitch")
    x.plot(step[:, 0], np.degrees(step[:, 2]), color=orange, lw=2, label="Roll")
    x.set(title="20 degree steps", xlabel="Time (s)", ylabel="Angle (deg)")
    x.legend(frameon=False)
    x = ax[0, 1]
    x.axvspan(0.5, 0.75, color=orange, alpha=0.15, lw=0)
    x.text(0.77, roll[np.argmax(np.abs(roll))] * 0.92, "0.08 N m gust on roll")
    x.plot(gust[:, 0], np.degrees(gust[:, 1]), color=teal, lw=1.5, label="Pitch")
    x.plot(gust[:, 0], roll, color=orange, lw=2, label="Roll")
    x.set(title="Gust and turbulence", xlabel="Time (s)", ylabel="Angle (deg)")
    x.set_ylim(-4.5, 11)
    x.legend(frameon=False, loc="upper right")
    x = ax[1, 0]
    for key, col, text in (("radio_gap_0.5_s", grey, "0.5 s radio gap"), ("radio_lost", orange, "Radio lost at 2 s"), ("battery_empty", teal, "Battery runs down")):
        r = cases[key][0]
        x.plot(r[:, 0], r[:, 1], color=col, lw=2, label=text)
    x.set(title="Fail-safe landings from 5 m", xlabel="Time (s)", ylabel="Height (m)", ylim=(-0.2, 6.6))
    x.axvspan(trace[np.argmax(trace[:, 1] <= 0), 0], lost.log[-1][0], ymax=0.12, color=orange, alpha=0.25, lw=0)
    x.text(7.9, 0.75, "propellers still turning", color="#8a3413")
    x.legend(frameon=False, loc="upper right")
    x = ax[1, 1]
    tilt = np.degrees(np.hypot(dead[:, 1], dead[:, 2]))
    keep = tilt < 180
    x.plot(dead[keep, 0], tilt[keep], color=orange, lw=2)
    x.axhline(75, color=grey, ls="--", lw=1)
    x.text(0.02, 79, "motors off above 75 deg", color="#555")
    x.set(title="One motor stops at 0.5 s: it cannot recover", xlabel="Time (s)", ylabel="Tilt (deg)", xlim=(0, 1), ylim=(0, 180))
    for x in ax.flat:
        x.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Control and fail-safe model: estimates, not flight data", fontsize=13)
    fig.savefig(a.out / "control_failsafe.png", dpi=130)

    for name in ("step_pitch", "step_roll", "gust", "robustness", "saturation", "saturation_beyond_limit", "motor_loss", "landing_speed_range_m_s", "landing_timer_height_m", "motors_run_on_ground_s"):
        print(f"{name}: {clean[name]}")
    for k, v in clean["failsafe"].items():
        print(f"{k}: {v}")
    for name, passed in targets.items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    return 1 if a.check and not all(targets.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
