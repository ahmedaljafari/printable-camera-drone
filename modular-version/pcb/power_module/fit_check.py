"""Puts the finished board, with its real part bodies, into the printed case and looks for collisions. Run with FreeCAD's Python: fit_check.py <board.step>"""
import sys, json, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../../cad"); step = sys.argv[1]
import build as c
import FreeCAD as App, Part
V = App.Vector; b = Part.Shape(); b.read(step)
h, fl = c.HEIGHT["P"], c.DOCK_T; bottom = -h + fl + c.BOARD_GAP
bb = [s for s in b.Solids if abs(s.BoundBox.XLength - 40) < .1 and abs(s.BoundBox.YLength - 36) < .1][0].BoundBox
b.translate(V(-bb.Center.x, 15 - bb.YMax, bottom - bb.ZMin))
case, lid = c.shell("P"), c.lid(); r = {"solids": len(b.Solids), "board_thickness": round(bb.ZLength, 2), "hits": []}; top = bottom
for i, s in enumerate(b.Solids):
    q = s.BoundBox; top = max(top, q.ZMax)
    for n, o in (("case", case), ("lid", lid)):
        if q.intersect(o.BoundBox):
            v = s.common(o).Volume
            if v > .02: r["hits"].append([n, i, round(v, 2), [round(x, 1) for x in (q.XMin, q.XMax, q.YMin, q.YMax, q.ZMin, q.ZMax)]])
r["free_height_to_lid"] = round(-c.LID - top, 2)
# plug of the CAN lead: 7 x 5 mm body, 4.3 high, pulled straight out through the opening
x0 = bb.ZLength
r["smallest_gap_board_to_case"] = round([s for s in b.Solids if abs(s.BoundBox.XLength - 40) < .1][0].distToShape(case.common(c.box(-30, -30, bottom + .05, 60, 60, 20)))[0], 2)
plug = c.box(-32, -8 - 3.6, bottom + bb.ZLength + .1, 11, 7.2, 4.1); r["plug_hits_mm3"] = round(plug.common(case).Volume, 2)
json.dump(r, open(H + "/fit_check.json", "w"), indent=1); print(json.dumps(r)[:1500])
assert not r["hits"] and r["plug_hits_mm3"] == 0 and r["free_height_to_lid"] > .3
