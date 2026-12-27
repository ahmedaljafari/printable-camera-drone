"""Makes a copy of the board with a simple camera model on it, for pictures only. The real board file is not changed.
Run with KiCad's Python: picture_with_camera.py <folder for the copy>
Camera size: 8.5 mm head and 8 mm lens are assumed, 5.85 mm total height, 12.5 mm wide cable. Measure the real one."""
import pcbnew, sys, os, math
out = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); K = 1 / 2.54      # VRML unit in KiCad: 0.1 inch
X, Y = 28.5, 15.8                                                                   # camera centre on the board
def shape(points, faces, col, shine=.3):
    p = ",".join("%.4f %.4f %.4f" % tuple(v * K for v in q) for q in points); f = ",".join(",".join(map(str, q)) + ",-1" for q in faces)
    return "Shape{appearance Appearance{material Material{diffuseColor %s specularColor .3 .3 .3 shininess %s}} geometry IndexedFaceSet{solid FALSE coord Coordinate{point[%s]} coordIndex[%s]}}\n" % (col, shine, p, f)
def box(x, y, z, a, b, c, col):
    p = [(x + i * a, y + j * b, z + k * c) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    return shape(p, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], col)
def disc(r, z, h, col, n=48):
    c = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return shape([(a, b, z) for a, b in c] + [(a, b, z + h) for a, b in c], [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col, .8)
w = "#VRML V2.0 utf8\n" + box(-4.25, -4.25, .05, 8.5, 8.5, 3.45, ".07 .07 .08") + disc(4, 3.5, 2.0, ".12 .12 .13") + disc(3.2, 5.5, .35, ".05 .05 .06") + disc(1.6, 5.85, .02, ".10 .16 .38")
w += box(-6.25, -14.6, .95, 12.5, 11.0, .15, ".80 .45 .08")                          # flat cable to J2
os.makedirs(out, exist_ok=True); wrl = os.path.join(out, "camera.wrl"); open(wrl, "w").write(w)
b = pcbnew.LoadBoard(os.path.join(H, "sensor_module.kicad_pcb")); f = pcbnew.FOOTPRINT(b); f.SetReference("CAM"); f.Reference().SetVisible(False); f.Value().SetVisible(False)
f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100 + X), pcbnew.FromMM(100 + Y))); m = pcbnew.FP_3DMODEL(); m.m_Filename = wrl.replace("\\", "/"); f.Models().push_back(m); b.Add(f)
pcbnew.SaveBoard(os.path.join(out, "with_camera.kicad_pcb"), b)
