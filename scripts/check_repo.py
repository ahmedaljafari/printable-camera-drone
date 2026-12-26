#!/usr/bin/env python3
"""Check tables, print files, links and README numbers. Exit 1 on any problem."""
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PARTS = {"arm_x4", "leg_x4", "bottom_plate_x1", "middle_plate_x1", "battery_deck_x1", "camera_mount_x1"}
BED = (220.0, 220.0)
FMEA_COLUMNS = ["id", "item", "failure_mode", "effect", "cause", "severity", "occurrence", "detection", "rpn", "mitigation", "test", "status"]


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_fmea(path=ROOT / "docs/fmea.csv"):
    rows, bad = read_csv(path), []
    if not 8 <= len(rows) <= 12:
        bad.append(f"FMEA has {len(rows)} rows, expected 8 to 12")
    if len({r["id"] for r in rows}) != len(rows):
        bad.append("FMEA has a repeated id")
    for r in rows:
        if list(r) != FMEA_COLUMNS or not all(r.values()):
            bad.append(f"FMEA {r.get('id')}: empty cell or wrong columns")
            continue
        s, o, d = (int(r[k]) for k in ("severity", "occurrence", "detection"))
        if not all(1 <= x <= 10 for x in (s, o, d)) or s * o * d != int(r["rpn"]):
            bad.append(f"FMEA {r['id']}: scores or RPN are wrong")
    plan = (ROOT / "docs/bench_test_plan.md").read_text(encoding="utf-8")
    bad += [f"FMEA {r['id']}: test {r['test']} is not in the bench plan" for r in rows if f"| {r['test']} |" not in plan]
    return bad


def check_bom(path=ROOT / "electronics/kicad/bom.csv"):
    rows = read_csv(path)
    bad = [f"BOM {r.get('ref')}: empty cell or bad quantity" for r in rows if None in r or not all(r.values()) or int(r["qty"]) < 1]
    if len({r["ref"] for r in rows}) != len(rows):
        bad.append("BOM has a repeated reference")
    return bad


def check_mesh(path):
    """Binary STL: closed surface, one body, positive volume, on the bed and inside it."""
    data = path.read_bytes()
    n = int.from_bytes(data[80:84], "little")
    if len(data) != 84 + 50 * n:
        return [f"{path.name}: not a complete binary STL"]
    kind = np.dtype([("normal", "<f4", 3), ("tri", "<f4", (3, 3)), ("attr", "<u2")])
    tri = np.frombuffer(data, kind, offset=84)["tri"].astype(float)
    bad = []
    _, idx = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    # every directed edge needs exactly one partner in the other direction
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    forward, count = np.unique(edges, axis=0, return_counts=True)
    backward = np.unique(edges[:, ::-1], axis=0)
    if len(forward) != len(backward) or (forward != backward).any() or (count != 1).any():
        bad.append(f"{path.name}: surface is not closed")
    parent = list(range(idx.max() + 1))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in forward:
        parent[root(a)] = root(b)
    if len({root(a) for a in np.unique(f)}) != 1:
        bad.append(f"{path.name}: more than one body")
    if np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() <= 0:
        bad.append(f"{path.name}: inside out")
    low, high = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    if ((high - low)[:2] > BED).any() or abs(low[2]) > 0.01:
        bad.append(f"{path.name}: does not fit the bed or does not lie on it")
    return bad


def check_links():
    bad = []
    for md in ROOT.rglob("*.md"):
        if any(part.startswith(".") or part == "node_modules" for part in md.relative_to(ROOT).parts):
            continue
        for link in re.findall(r"\]\(([^)#]+)[^)]*\)", md.read_text(encoding="utf-8")):
            if "://" not in link and not (md.parent / link).exists():
                bad.append(f"{md.relative_to(ROOT)}: link to missing {link}")
    return bad


def check_readme_numbers():
    """The README must quote what the scripts calculate today."""
    sys.path.insert(0, str(ROOT / "simulation"))
    sys.path.insert(0, str(ROOT / "scripts"))
    import powertrain as pt
    import verify_budget as vb

    p, rows = pt.load_params(), pt.load_budget()
    full = pt.flying_mass_g(rows)
    x, y, _ = vb.centre_of_gravity(rows)
    results = ROOT / "simulation/results"
    e = json.loads((results / "battery.json").read_text(encoding="utf-8"))["endurance"]
    c = json.loads((results / "control.json").read_text(encoding="utf-8"))
    hover = [e[k]["hover_min"] for k in ("low", "nominal")]
    speed = c["landing_speed_range_m_s"]
    expected = [
        f"{pt.flying_mass_g(rows, wiring=False):.0f} g, {full:.0f} g with wiring",
        f"{(x * x + y * y) ** 0.5:.1f} mm from the centre",
        f"{pt.full_throttle(p, 0.5)['thrust_g'] / full:.1f}:1 half charged, {pt.full_throttle(p, 1.0, settled=False)['thrust_g'] / full:.1f}:1 full",
        f"{pt.limited_throttle(p)['thrust_g'] / full:.1f}:1 |",
        f"{hover[0]:.1f} to {hover[1]:.1f} min",
        f"{e['optimistic']['hover_min']:.1f} minutes",
        f"{speed[0]:.1f} to {speed[1]:.1f} m/s",
        f"about {c['landing_timer_height_m']:.0f} m the 10 s timer",
        f"on the ground for about {c['motors_run_on_ground_s']:.0f} s",
    ]
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return [f"README does not contain the current value: {s}" for s in expected if s not in text]


def main():
    meshes = {q.stem: q for q in (ROOT / "cad/stl").glob("*.stl")}
    checks = {
        "FMEA table": check_fmea(),
        "Power board parts list": check_bom(),
        "Print files present": [] if set(meshes) == PARTS else [f"STL files differ: {sorted(set(meshes) ^ PARTS)}"],
        "Print files closed and on the bed": [m for q in meshes.values() for m in check_mesh(q)],
        "Links in documents": check_links(),
        "README numbers": check_readme_numbers(),
    }
    for name, problems in checks.items():
        print(f"{'FAIL' if problems else 'PASS'}  {name}")
        for m in problems:
            print(f"      {m}")
    return 1 if any(checks.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
