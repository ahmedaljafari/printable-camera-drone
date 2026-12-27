"""Puts the finished board, with its real part bodies, into the printed case and looks for collisions. Run with FreeCAD's Python: fit_check.py <board.step>"""
import sys, json, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../../cad"); step = sys.argv[1]
import build as c
import math
import FreeCAD as App, Part
V = App.Vector; b = Part.Shape(); b.read(step)
h, fl = c.HEIGHT["S"], c.FLOOR; top = -h + fl + c.S_GAP + 1.6          # the parts side faces the ground
b.rotate(V(0, 0, 0), V(0, 1, 0), 180)
pcb = lambda: [s for s in b.Solids if abs(s.BoundBox.XLength - 44) < .1 and abs(s.BoundBox.YLength - 36.8) < .1][0]
bb = pcb().BoundBox; b.translate(V(-bb.Center.x, 15 - bb.YMax, top - bb.ZMax)); bb = pcb().BoundBox
case, lid = c.shell("S"), c.lid(); r = {"solids": len(b.Solids), "board_thickness": round(bb.ZLength, 2), "hits": []}
low, high = 0, -99
for i, s in enumerate(b.Solids):
    q = s.BoundBox; low = min(low, q.ZMin); high = max(high, q.ZMax)
    for n, o in (("case", case), ("lid", lid)):
        if q.intersect(o.BoundBox):
            v = s.common(o).Volume
            if v > .02: r["hits"].append([n, i, round(v, 2), [round(x, 1) for x in (q.XMin, q.XMax, q.YMin, q.YMax, q.ZMin, q.ZMax)]])
r["free_height_parts_to_floor"] = round(low + h - fl, 2); r["free_height_to_lid"] = round(-c.LID - high, 2)
r["smallest_gap_board_to_case"] = round(pcb().distToShape(case.common(c.box(-30, -30, bb.ZMin + .05, 60, 60, 20)))[0], 2)
# camera body (21 x 12.5 x 5.85 mm, lens on top of an assumed 8.5 mm square head): is it clear of the parts and the case?
cx, cy = c.CAM; z = bb.ZMin
cam = c.box(cx - 4.25, cy - 4.25, z - 3.5, 8.5, 8.5, 3.5).fuse(c.cyl(cx, cy, z - 5.85, 8, 5.85))
r["camera_hits_mm3"] = round(sum(cam.common(s).Volume for s in b.Solids) + cam.common(case).Volume, 2)
# free view of the distance sensor: both light cones, 55.5 x 61 degrees, starting inside the sensor
tof = [s for s in b.Solids if abs(s.BoundBox.XLength - 6.4) < .02 and abs(s.BoundBox.YLength - 3.03) < .02][0].BoundBox
def cone(x, deep):
    z0 = tof.ZMin + deep; d = z0 + h + .5; a, e = d * math.tan(math.radians(27.75)), d * math.tan(math.radians(30.5)); y = tof.Center.y
    q = lambda k: Part.makePolygon([V(x + i * a * k, y + j * e * k, z0 - d * k) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
    return Part.makeLoft([q(.02), q(1)], True)
r["view_blocked_mm3"] = round(sum(cone(tof.Center.x + x, deep).common(case).Volume for x, deep in ((1.72, .45), (-2.28, .62))), 3)
json.dump(r, open(H + "/fit_check.json", "w"), indent=1); print(json.dumps(r)[:1800])
assert not r["hits"] and r["camera_hits_mm3"] == 0 and r["view_blocked_mm3"] == 0 and min(r["free_height_parts_to_floor"], r["free_height_to_lid"], r["smallest_gap_board_to_case"]) > .3
