"""Trains and checks both classifiers on simulated units, writes them as C code. Run: python software/ml/train.py   (about a minute)"""
import json, numpy as np, time; from pathlib import Path
from plant import *
from sklearn.neural_network import MLPClassifier; from sklearn.linear_model import LogisticRegression; from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline; from sklearn.metrics import confusion_matrix; from sklearn.model_selection import cross_val_score
from concurrent.futures import ProcessPoolExecutor
H = Path(__file__).resolve().parent
CF = lambda F: np.column_stack([np.log(np.maximum(F[:, 0], 1e-5)), F[:, 3] * 100, F[:, 5] * 100, F[:, 2] * 100])      # load features
def FF(F, B):                                                                                                    # change against the first healthy run of the same unit
    r = lambda i, e: np.log((np.maximum(F[:, i], 0) + e) / (np.maximum(B[:, i], 0) + e))
    return np.column_stack([r(0, 3e-5), r(2, 1e-3), r(3, 2e-3), r(5, 1e-3), r(6, 2e-3), r(7, 5e-3), (F[:, 2] - B[:, 2]) * 100, (F[:, 5] - B[:, 5]) * 100, F[:, 8] - B[:, 8], r(9, 5e-3)])
def data(a):
    seed, n, wide, noise = a; rng = np.random.default_rng(seed); c = rng.integers(0, 4, n); f = rng.integers(0, 5, n); p = units(rng, n, c, wide)
    f = np.where((f == 3) & (c == 0), 0, f)                                  # nothing to come loose on a bare motor
    q0 = start(rng, c); B = features(simulate(rng, p, q0, noise=noise)); q1 = q0 + rng.normal(0, .03, n)
    F = features(simulate(rng, break_(rng, later(rng, p, wide), f, q1), q1, noise=noise)); return CF(B), c, FF(F, B), f
def c_linear(name, m, labels):
    sc, l = m[0], m[-1]; fmt = lambda a: ",".join(f"{x:.6g}f" if "." in f"{x:.6g}" or "e" in f"{x:.6g}" else f"{x:.6g}.0f" for x in np.ravel(a)); no, ni = l.coef_.shape
    return f"""/* {', '.join(f'{i} {t}' for i, t in enumerate(labels))} */
int rm_{name}(const float x[{ni}], float p[{no}]) {{
    static const float M[{ni}] = {{{fmt(sc.mean_)}}}, S[{ni}] = {{{fmt(sc.scale_)}}}, A[{no}][{ni}] = {{{fmt(l.coef_)}}}, b[{no}] = {{{fmt(l.intercept_)}}};
    float m = -1e9f, s = 0; int i, j, k = 0;
    for (j = 0; j < {no}; j++) {{ p[j] = b[j]; for (i = 0; i < {ni}; i++) p[j] += (x[i] - M[i]) / S[i] * A[j][i]; if (p[j] > m) {{ m = p[j]; k = j; }} }}
    for (j = 0; j < {no}; j++) {{ p[j] = expf(p[j] - m); s += p[j]; }}
    for (j = 0; j < {no}; j++) p[j] /= s;
    return p[k] < 0.7f ? -1 : k;                          /* -1 = not sure */
}}
"""
def c_net(name, m, labels):
    sc, net = m[0], m[-1]; fmt = lambda a: ",".join(f"{x:.6g}f" if "." in f"{x:.6g}" or "e" in f"{x:.6g}" else f"{x:.6g}.0f" for x in np.ravel(a)); W, b = net.coefs_, net.intercepts_; ni, nh, no = W[0].shape[0], W[0].shape[1], W[1].shape[1]
    return f"""/* {', '.join(f'{i} {l}' for i, l in enumerate(labels))} */
int rm_{name}(const float x[{ni}], float p[{no}]) {{
    static const float M[{ni}] = {{{fmt(sc.mean_)}}}, S[{ni}] = {{{fmt(sc.scale_)}}};
    static const float A[{ni}][{nh}] = {{{fmt(W[0])}}}, a[{nh}] = {{{fmt(b[0])}}}, B[{nh}][{no}] = {{{fmt(W[1])}}}, b[{no}] = {{{fmt(b[1])}}};
    float h[{nh}], m = -1e9f, s = 0; int i, j, k = 0;
    for (j = 0; j < {nh}; j++) {{ h[j] = a[j]; for (i = 0; i < {ni}; i++) h[j] += (x[i] - M[i]) / S[i] * A[i][j]; h[j] = tanhf(h[j]); }}
    for (j = 0; j < {no}; j++) {{ p[j] = b[j]; for (i = 0; i < {nh}; i++) p[j] += h[i] * B[i][j]; if (p[j] > m) {{ m = p[j]; k = j; }} }}
    for (j = 0; j < {no}; j++) {{ p[j] = expf(p[j] - m); s += p[j]; }}
    for (j = 0; j < {no}; j++) p[j] /= s;
    return p[k] < 0.7f ? -1 : k;                          /* -1 = not sure */
}}
"""
if __name__ == "__main__":
    t0 = time.time(); jobs = [(1, 1500, 1, 1), (2, 1500, 1, 1), (103, 1200, 1, 1), (104, 1200, 1.5, 2)]     # test units: new seeds, first used after the features were final
    with ProcessPoolExecutor(2) as ex: D = list(ex.map(data, jobs))
    tr = [np.concatenate([D[0][i], D[1][i]]) for i in range(4)]; test, hard = D[2], D[3]; rep = {"note": "simulated units only; not measured on real motors", "train_units": len(tr[1]), "test_units": len(test[1])}; code = []; models = {}
    for name, ix, iy, labels in (("config", 0, 1, CONFIG), ("fault", 2, 3, FAULT)):
        cand = {"logistic": LogisticRegression(max_iter=3000), **{f"net alpha {a}": MLPClassifier((12,), "tanh", alpha=a, max_iter=3000, random_state=0, solver="lbfgs") for a in (3, 30)}, "forest (comparison only)": RandomForestClassifier(150, min_samples_leaf=2, random_state=0, n_jobs=1)}; r = {}; best = 0
        for k, m in cand.items():
            m = make_pipeline(StandardScaler(), m); cv = float(cross_val_score(m, tr[ix], tr[iy], cv=4, n_jobs=2).mean()); m.fit(tr[ix], tr[iy]); r[k] = {"cross_validation": round(cv, 3), "test": round(float(m.score(test[ix], test[iy])), 3), "harder_units": round(float(m.score(hard[ix], hard[iy])), 3)}
            if "forest" not in k and cv > best: best, models[name], r["used"] = cv, m, k       # chosen without looking at the test units
        P = models[name].predict_proba(test[ix]); sure = P.max(1) >= .7; y = P.argmax(1); r["answers"] = {"answers_given": round(float(sure.mean()), 3), "correct_when_sure": round(float((y == test[iy])[sure].mean()), 3)}
        r["labels"] = labels; r["confusion_test"] = confusion_matrix(test[iy], y).tolist(); rep[name] = r; code.append((c_linear if r["used"] == "logistic" else c_net)("classify_" + name, models[name], labels))
    ok = (test[3] == 0); y = models["fault"].predict_proba(test[2]); rep["fault"]["false_alarms_healthy"] = round(float(((y.argmax(1) != 0) & (y.max(1) >= .7))[ok].mean()), 3); rep["fault"]["missed_faults"] = round(float(((y.argmax(1) == 0) & (y.max(1) >= .7))[~ok].mean()), 3)
    (H / "../core/rm_model.c").write_text('/* Written by software/ml/train.py. Trained on simulated motors only: train again with measured data before use. */\n#include <math.h>\n#include "rm_model.h"\n' + "\n".join(code), encoding="utf-8", newline="\n")
    (H / "../core/rm_model.h").write_text("""#ifndef RM_MODEL_H
#define RM_MODEL_H
#include "rm_core.h"
/* x: see CF and FF in software/ml/train.py. p: probability of each class. Result: class, or -1 when not sure. */
RM_API int rm_classify_config(const float x[4], float p[4]);
RM_API int rm_classify_fault(const float x[10], float p[5]);
#endif
""", encoding="utf-8", newline="\n")
    np.savez_compressed(H / "check.npz", xc=test[0][:300], pc=models["config"].predict_proba(test[0][:300]), xf=test[2][:300], pf=models["fault"].predict_proba(test[2][:300]))
    rep["seconds"] = round(time.time() - t0); (H / "results.json").write_text(json.dumps(rep, indent=1) + "\n"); print(json.dumps(rep, indent=1))
