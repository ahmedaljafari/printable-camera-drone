"""Finds position gains for the motor with few test moves (Bayesian optimisation), one set per recognised load, in simulation.
On the real machine each trial is one short move with a low torque limit. Run: python software/ml/tune.py"""
import json, warnings, numpy as np; from pathlib import Path
from plant import *
from sklearn.gaussian_process import GaussianProcessRegressor as GP; from sklearn.gaussian_process.kernels import Matern, WhiteKernel
from scipy.stats import norm
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent
LO, HI = np.log([.3, .003]), np.log([15., .15]); START = np.log([2.0, .03])        # kp in Nm/rad, kd in Nm s/rad
def step(t):                                                                         # 30 degrees in 0.6 s, smooth, then hold
    x = min(t / .6, 1); return np.radians(30) * (10 * x**3 - 15 * x**4 + 6 * x**5), (np.radians(30) * (30 * x**2 - 60 * x**3 + 30 * x**4) / .6 if x < 1 else 0)
def cost(P, q0, seed, x):
    """x: list of gain pairs. Worst of the test units: following error, error at rest and nervous torque."""
    m, n = len(x), len(q0); p = {k: np.tile(v, m) for k, v in P.items()}; g = np.repeat(np.exp(x), n, 0)
    t, q, w, tq, e, el = simulate(np.random.default_rng(seed), p, np.tile(q0, m), step, 1.2, g[:, 0], g[:, 1], every=2)
    c = np.degrees(np.sqrt((el**2).mean(0))) + np.degrees(np.abs(el[-200:]).mean(0)) + 100 * np.diff(tq, axis=0).std(0); return np.nan_to_num(c, nan=99).clip(0, 99).reshape(m, n).max(1)
def one(a):
    c, seed = a; rng = np.random.default_rng(1000 * c + seed); C = np.full(3, c); P, V = units(rng, 3, C), units(rng, 30, np.full(30, c)); q0, qv = start(rng, C), start(rng, np.full(30, c))
    f = lambda x, s: cost(P, q0, s, x); X = np.vstack([START, rng.uniform(LO, HI, (5, 2))]); Y = f(X, seed); R = np.vstack([START, rng.uniform(LO, HI, (19, 2))]); YR = f(R, seed)
    for i in range(14):
        gp = GP(Matern(length_scale=[1, 1], nu=2.5) + WhiteKernel(1e-2, (1e-4, 1)), normalize_y=True, random_state=0).fit((X - LO) / (HI - LO), np.log(Y)); Z = rng.uniform(LO, HI, (600, 2)); mu, s = gp.predict((Z - LO) / (HI - LO), return_std=True)
        b = np.log(Y).min(); u = (b - mu) / s; z = Z[np.argmax((b - mu) * norm.cdf(u) + s * norm.pdf(u))]; X = np.vstack([X, z]); Y = np.append(Y, f(z[None], seed + i))
    best = [START, R[YR.argmin()], X[Y.argmin()]]; return c, [float(v) for v in cost(V, qv, 77, best)], np.exp(best[2]).tolist()     # judged on 30 other units of the same kind
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(one, [(c, s) for c in range(4) for s in range(4)]))
    rep = {"note": "simulated; score = worst of 30 new units, lower is better; median of 4 repeats; 20 trial moves each"}
    for c in range(4):
        r = [x for x in R if x[0] == c]; m = np.median([x[1] for x in r], 0); k = np.median([x[2] for x in r], 0); rep[CONFIG[c]] = {"start gains": round(m[0], 2), "random search": round(m[1], 2), "learned search": round(m[2], 2), "kp_nm_per_rad": round(k[0], 2), "kd_nm_s_per_rad": round(k[1], 4)}
    (H / "tuning.json").write_text(json.dumps(rep, indent=1) + "\n"); print(json.dumps(rep, indent=1))
