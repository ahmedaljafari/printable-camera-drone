"""The C models on the board must give the same answer as the trained ones, and the whole chain must work on fresh simulated motors."""
import sys, unittest, numpy as np; from pathlib import Path
B = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(B / "ml"), str(B / "core")]
from plant import *; from train import CF, FF; import ctypes as C
F = C.POINTER(C.c_float); lib.rm_classify_config.argtypes = lib.rm_classify_fault.argtypes = [F, F]
def run(f, x, n): p = (C.c_float * n)(); k = f((C.c_float * len(x))(*x), p); return k, np.array(p[:])
class Models(unittest.TestCase):
    def test_c_equals_python(s):
        d = np.load(B / "ml/check.npz")
        for f, x, p, n in ((lib.rm_classify_config, d["xc"], d["pc"], 4), (lib.rm_classify_fault, d["xf"], d["pf"], 5)):
            for a, want in zip(x, p):
                k, got = run(f, a, n); s.assertLess(abs(got - want).max(), 2e-3); s.assertTrue(k == want.argmax() if want.max() > .702 else k == -1 if want.max() < .698 else True)
    def test_known_load_and_friction(s):              # the C estimate against the values put into the simulation
        rng = np.random.default_rng(5); n = 60; c = np.full(n, 2); p = units(rng, n, c); f = features(simulate(rng, p, start(rng, c)))
        s.assertLess(np.median(abs(f[:, 0] / (p["JM"] + p["JL"]) - 1)), .15); s.assertLess(np.median(abs(f[:, 2] - p["fc"])), .0025)
    def test_fresh_units(s):
        rng = np.random.default_rng(99); n = 200; c = rng.integers(0, 4, n); f = rng.integers(0, 3, n); p = units(rng, n, c); q = start(rng, c); b = features(simulate(rng, p, q)); a = features(simulate(rng, break_(rng, later(rng, p), f, q), q))
        k = np.array([run(lib.rm_classify_config, x, 4)[0] for x in CF(b)]); s.assertGreater((k == c)[k >= 0].mean(), .9); k = np.array([run(lib.rm_classify_fault, x, 5)[0] for x in FF(a, b)]); s.assertGreater((k == f)[k >= 0].mean(), .93)
if __name__ == "__main__": unittest.main()
