"""Pictures for the report, made with the real C logic and simulated motors. Run: python software/simulation/pictures.py"""
import sys, json, numpy as np; from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "software/simulation"), str(R / "software/core")]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from ctypes import byref
from bench import Bench, lib; import rm
INK, MUTE, GRID, C1, C2 = "#0b0b0b", "#52514e", "#e1e0d9", "#2a78d6", "#1baf7a"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})
def start():
    b = Bench(); rows = {k: [] for k in ("Module detected", "5 V and EN", "Battery voltage", "Sensors on")}; T = 700
    for t in range(T):
        if t == 100: b.module = "sensor"
        if t == 550: b.module = None
        b.step(); o = b.out
        for k, v in zip(rows, (b.h.state > 0, o.v5_en, o.vplus_en, b.nout.sensor_pins_on)): rows[k].append(bool(v))
    f, a = plt.subplots(figsize=(7.4, 2.5), dpi=200)
    for i, (k, v) in enumerate(rows.items()):
        d = np.diff(np.r_[0, np.array(v, int), 0]); [a.barh(-i, e - s, left=s, height=.42, color=C1) for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
        s = np.where(d == 1)[0][0]; a.text(s - 6, -i, f"{s - 100} ms", ha="right", va="center", color=MUTE, fontsize=9)
    for x, s in ((100, "module inserted"), (550, "module removed")): a.axvline(x, color=MUTE, lw=.8, ls=(0, (3, 3)), zorder=0); a.text(x, .62, s, ha="center", fontsize=9)
    a.set_yticks([0, -1, -2, -3], rows); a.set_xlim(0, T); a.set_ylim(-3.5, .55); a.set_xlabel("time, ms"); a.tick_params(length=0); a.spines["left"].set_visible(False); f.tight_layout(); f.savefig(R / "pictures/software_start.png"); plt.close(f)
def ml():
    r = json.loads((R / "software/ml/results.json").read_text()); names = {"config": ("Configuration", ["motor only", "empty arm", "loaded arm", "antenna"]), "fault": ("Fault", ["healthy", "friction", "weak motor", "loose joint", "obstacle"])}
    f, ax = plt.subplots(1, 2, figsize=(7.4, 3.5), dpi=200)
    for a, (k, (t, l)) in zip(ax, names.items()):
        m = np.array(r[k]["confusion_test"], float); m = 100 * m / m.sum(1, keepdims=True); a.imshow(m, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#ffffff", "#cde2fb", "#2a78d6", "#0d366b"]), vmin=0, vmax=100)
        for i in range(len(l)):
            for j in range(len(l)): a.text(j, i, f"{m[i, j]:.0f}", ha="center", va="center", color="white" if m[i, j] > 45 else INK, fontsize=9)
        a.set_xticks(range(len(l)), l, rotation=35, ha="right"); a.set_yticks(range(len(l)), l); a.set_title(t + " (% of cases)", fontsize=10, loc="left"); a.set_xlabel("answer of the model"); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]
        a.set_xticks(np.arange(-.5, len(l)), minor=True); a.set_yticks(np.arange(-.5, len(l)), minor=True); a.grid(which="minor", color="white", lw=2); a.tick_params(which="minor", length=0)
    ax[0].set_ylabel("true state (simulated)"); f.tight_layout(); f.savefig(R / "pictures/ml_results.png"); plt.close(f)
start(); ml()
