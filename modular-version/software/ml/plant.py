"""Simulated turning motor (GM5208 size) with load, friction, cogging, play, obstacle and sensor noise. Many units at once.
All values are assumptions or estimates; none was measured on real parts."""
import sys, numpy as np; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
import rm; from rm import lib; from ctypes import byref, c_float
CONFIG = ["motor only", "arm, empty", "arm, loaded", "antenna"]
FAULT = ["healthy", "friction", "weak motor", "loose joint", "obstacle"]
G, TMAX, DT = 9.81, .17, 5e-4
def units(rng, n, config, wide=1.0):
    """Random healthy units. wide > 1 stretches the spread beyond the training range."""
    c = np.broadcast_to(config, n); u = lambda a, b: a + (b - a) * (.5 + wide * (rng.random(n) - .5))
    link, load, panel = u(.016, .024), u(.02, .09), u(.07, .16)
    JL = np.choose(c, [np.full(n, 3e-5), link * .12**2 / 3 + 2e-5, link * .12**2 / 3 + load * .12**2 + 2e-5, panel * (.15**2 / 12 + .012**2) + 6e-5])
    mgl = np.choose(c, [np.zeros(n), link * .06, link * .06 + load * .12, np.zeros(n)]) * G
    return dict(c=c, JM=u(5e-5, 8e-5), JL=JL, mgl=mgl, tilt=np.where(c == 3, panel * G * .012 * np.sin(np.radians(u(-4, 4))), 0), b=u(1e-4, 4e-4), fc=u(.003, .010), cog=u(.001, .005), kt=np.ones(n), gap=np.zeros(n), stop=np.full(n, 99.), kstop=np.zeros(n), ph=rng.random(n) * 6.28)
def later(rng, p, wide=1.0):
    """The same units another day: a little warmer, a little more or less friction."""
    n = len(p["b"]); v = lambda s: 1 + wide * s * (2 * rng.random(n) - 1)
    return {**p, "b": p["b"] * v(.25), "fc": p["fc"] * v(.2), "kt": p["kt"] * v(.05)}
def break_(rng, p, f, q0):
    n = len(p["b"]); u = lambda a, b: a + (b - a) * rng.random(n); q = dict(p)
    q["fc"] = np.where(f == 1, p["fc"] + u(.008, .045), p["fc"]); q["kt"] = np.where(f == 2, p["kt"] * u(.5, .82), p["kt"]); q["gap"] = np.where(f == 3, np.radians(u(1.5, 6)), 0)
    q["stop"] = np.where(f == 4, q0 + np.radians(u(2, 16)), 99.); q["kstop"] = np.where(f == 4, u(.3, 2), 0); return q
def test_move(t): w1, w2 = 2 * np.pi * .7, 2 * np.pi * 2.3; r = min(1, t / .5); return r * (.35 * np.sin(w1 * t) + .10 * np.sin(w2 * t)), r * (.35 * w1 * np.cos(w1 * t) + .10 * w2 * np.cos(w2 * t))
def simulate(rng, p, q0, ref=test_move, T=4.0, kp=2.0, kd=.03, noise=1.0, every=20):
    n = len(p["b"]); q = q0.copy(); w = np.zeros(n); ql = q0.copy(); wl = np.zeros(n); k = 25.0; d = .6 * np.sqrt(k * np.minimum(p["JM"], p["JL"])); out = []; tau = np.zeros(n); qm, wm = q, w
    for i in range(int(T / DT)):
        r, rw = ref(i * DT)
        if i % 4 == 0:                                                       # 2 kHz control with measured values
            qm = q + rng.normal(0, 3e-4 * noise, n); wm = w + rng.normal(0, .03 * noise, n); tau = np.clip(kp * (q0 + r - qm) + kd * (rw - wm), -TMAX, TMAX)   # what the controller believes
        if i % every == 0: out.append((i * DT, qm, wm, tau + rng.normal(0, .0015 * noise, n), q0 + r - qm, ql - q0 - r))
        x = q - ql; g = np.maximum(np.abs(x) - p["gap"] / 2, 0) * np.sign(x); link = k * g + np.where(np.abs(x) >= p["gap"] / 2, d, 0) * (w - wl)
        fr = p["b"] * w + p["fc"] * np.tanh(w / .03) + p["cog"] * np.sin(14 * q + p["ph"])
        w = w + DT * (tau * p["kt"] - fr - link) / p["JM"]
        wl = wl + DT * (link - p["mgl"] * np.sin(ql) - p["tilt"] * np.cos(ql) - p["kstop"] * np.maximum(ql - p["stop"], 0)) / p["JL"]; q = q + DT * w; ql = ql + DT * wl
    return [np.array([o[0] for o in out])] + [np.array([o[j] for o in out]) for j in range(1, 6)]
def features(run):
    """Same C function as on the board."""
    t, q, w, tq, e, _ = run; F = np.zeros((q.shape[1], 10)); buf = (c_float * 10)(); add = lib.rm_ident_add
    Q, W, TQ, Er, tt = q.T.tolist(), w.T.tolist(), tq.T.tolist(), e.T.tolist(), t.tolist()
    for i in range(len(F)):
        s = rm.Ident(); r = byref(s); lib.rm_ident_init(r)
        for a in zip(tt, Q[i], W[i], TQ[i], Er[i]): add(r, *a)
        assert lib.rm_ident_features(r, buf); F[i] = buf[:]
    return F
def start(rng, c): return np.where(np.isin(c, (1, 2)), rng.uniform(-1.2, 1.2, len(c)), rng.uniform(-3, 3, len(c)))
