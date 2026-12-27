"""Turns the antenna and the robot link and looks for collisions. Run with FreeCAD's python."""
import json, os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0])
def sweep(parts, moving, centre, axis, angles):
    mov = [(n, s) for n, s, c in parts if n in moving]; rest = [(n, s) for n, s, c in parts if n not in moving and "Motor GM" not in n]
    hits, gap = {}, 1e9
    for a in angles:
        for n, s in mov:
            t = s.copy(); t.rotate(V(*centre), V(*axis), a)
            for m, o in rest:
                d = t.distToShape(o)[0]
                if d < .3: hits.setdefault(a, []).append(m)
                else: gap = min(gap, d)
    return hits, round(gap, 1)
h, g = sweep(turntable(), ("Antenna panel 150x150", "Turntable top"), (85, 0, 0), (0, 0, 1), range(0, 360, 15))
print("antenna full turn: hits", h, "smallest gap", g)
h2, g2 = sweep(joint(0), ("Link 120 mm",), (66, 0, 62), (1, 0, 0), range(-180, 180, 10))
print("link hits", h2, "smallest gap", g2)
free = [a for a in range(-180, 180, 10) if a not in h2]
json.dump({"antenna_full_turn_hits": len(h), "antenna_gap_mm": g, "link_free_deg": len(free) * 10 - 10, "link_blocked_at": sorted(h2)}, open(os.path.join(HERE, "motion_report.json"), "w"), indent=1)
