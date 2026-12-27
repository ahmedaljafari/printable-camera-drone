"""Parametric CAD of the reconfigurable module family (FreeCAD 1.1, run headless).

  "C:/Program Files/FreeCAD 1.1/bin/python.exe" cad/build.py

Plain description: small electronics boxes with a sliding dovetail connector,
a dock plate, taller drone legs, an antenna turntable and a one-joint robot arm.
Units: mm. The dock hangs below its host: mounting face at z = 0, modules below.
"""
import json, math, os, sys
FC = "C:/Program Files/FreeCAD 1.1/"
sys.path[:0] = [FC + "bin", FC + "Mod/Part", FC + "Mod/Mesh", FC + "Mod/Import"]
import FreeCAD as App, Part, MeshPart
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
DRONE = os.path.join(HERE, "../../cad/step/drone_assembly.step")

# ---- common interface, the same on every host and module ----
SIZE, R = 50.0, 6.0           # footprint and corner radius
TON_H, TON_LOW, TON_TOP = 3.0, 38.0, 44.0   # dovetail tongue: height, width at the body, width at the face
GAP = 0.2                     # sliding gap per side
WEB = 2.0                     # plate behind the slot
SLOT_D = TON_H + GAP          # slot depth
DOCK_T = WEB + SLOT_D         # 5.2 mm
END = 3.0                     # closed end of the slot (stop)
EAR_W, EAR_L = 14.0, 9.0      # rear ear that takes the single lock screw
EAR_Y = SIZE / 2 + 4.5
LID, WALL, FLOOR = 2.5, 2.4, 2.0
DECK_UP = 5          # battery deck higher than on the first drone
LID_X = 15.5                  # rear lid screws, distance from the middle
N_PIN, PITCH = 10, 3.6
GRID = 30.5                   # screw pattern of common flight electronics
BOARD_GAP = 1.4               # free height under the power board: gives the spring pins (Mill-Max 0906-1, 4.50 mm) 0.9 mm of travel of 1.4
BOARD_HOLES = [(x, y) for x in (-17.8, 17.8) for y in (12.8, -18.8)]
S_GAP = 5.0                   # free height under the sensor board: its parts and the camera face the ground
S_HOLES = [(x, y) for x in (-19.6, 19.6) for y in (12.6, -19.4)]
CAM, TOF_WINDOW = (-6.5, -0.8), (9.2, 0.0)   # camera axis; window centre of the distance sensor (sensor body at x = 9.5)
HEIGHT = {"P": 16.0, "S": 14.0, "A": 16.0}

def box(x0, y0, z0, dx, dy, dz): return Part.makeBox(dx, dy, dz, V(x0, y0, z0))
def cyl(x, y, z0, d, h, axis=V(0, 0, 1)): return Part.makeCylinder(d / 2, h, V(x, y, z0), axis)
def rbox(w, l, z0, h, r, cx=0, cy=0):
    b = box(cx - w / 2, cy - l / 2, z0, w, l, h)
    e = [e for e in b.Edges if abs(e.tangentAt(e.FirstParameter).z) > .99]
    return b.makeFillet(r, e)
def outline(z0, h):
    """Square with the rear ear."""
    return rbox(SIZE, SIZE, z0, h, R).fuse(rbox(EAR_W, EAR_L + 6, z0, h, 2.5, 0, SIZE / 2 + EAR_L / 2 - 3)).removeSplitter()
def front_ear(z0, h): return rbox(12, 12, z0, h, 2.5, 0, -SIZE / 2 - 1)   # reaches y = -32
FRONT_Y = -SIZE / 2 - 3.6
def prism(pts, y0, dy):
    w = Part.makePolygon([V(x, y0, z) for x, z in pts + pts[:1]])
    return Part.Face(w).extrude(V(0, dy, 0))
def dove(z_low, g, y0, dy, h):
    a, b = TON_LOW / 2 + g, TON_TOP / 2 + g
    return prism([(-a, z_low), (a, z_low), (b, z_low + h), (-b, z_low + h)], y0, dy)
def slot_cut(z_open):
    """Slot open at the front (-y), with its mouth at height z_open. A key stays in the rear half: a reversed module is stopped by it."""
    return dove(z_open, GAP, -SIZE / 2 - 1, SIZE + 1 - END, SLOT_D).cut(box(-3, 12, z_open - 1, 6, 20, SLOT_D + 2))
def pin_window(z0, h): return box(-18.4, -4, z0, 36.8, 8, h)

def dock(csk=True):
    s = outline(-DOCK_T, DOCK_T).cut(slot_cut(-DOCK_T)).cut(pin_window(-WEB, WEB))
    for x in (-GRID / 2, GRID / 2):
        for y in (-GRID / 2, GRID / 2):
            s = s.cut(cyl(x, y, -WEB - 1, 3.4, WEB + 2))
            if csk: s = s.cut(Part.makeCone(3.2, 1.6, 1.8, V(x, y, -WEB)))
    return s.cut(cyl(0, EAR_Y, -DOCK_T - 1, 4.2, DOCK_T + 2))   # brass insert M3

def lid():
    """Lid with the tongue. Local: shoulder at z = 0, tongue above."""
    s = outline(-LID, LID).fuse(front_ear(-LID, LID)).fuse(dove(0, 0, -SIZE / 2 + .5, SIZE - END - 1, TON_H))
    y = SIZE / 2 - END - .5                                      # rear end of the tongue: ramp that presses the spring pins in
    w = Part.makePolygon([V(-18.4, y + .1, TON_H - 1.5), V(-18.4, y + .1, TON_H + .1), V(-18.4, y - 3.5, TON_H + .1), V(-18.4, y - 3.2, TON_H), V(-18.4, y + .1, TON_H - 1.5)])
    s = s.cut(Part.Face(w).extrude(V(36.8, 0, 0)))
    s = s.cut(box(-3.4, 11.6, 0, 6.8, 20, 5))                   # notch for the key
    s = s.cut(box(-18.4, -4, TON_H - 1.6, 36.8, 8, 2))          # pad board, flush
    s = s.cut(box(-17, -2, -LID - 1, 34, 4, LID + TON_H + 1))   # wires to the pads
    for x in (-LID_X, LID_X):                                    # rear lid screws: their heads must stay clear of the slanted rail
        s = s.cut(cyl(x, 19.4, -LID - 1, 2.8, LID + 5)).cut(cyl(x, 19.4, -0.2, 5.2, 5))
    s = s.cut(cyl(0, FRONT_Y, -LID - 1, 2.8, LID + 2)).cut(Part.makeCone(1.4, 2.8, 1.5, V(0, FRONT_Y, -1.5)))
    return s.cut(cyl(0, EAR_Y, -LID - 1, 3.4, LID + 2)).removeSplitter()

def shell(kind):
    h = HEIGHT[kind]; bot = -h; through = kind == "P"
    s = outline(bot, h - LID).fuse(front_ear(-LID - 7.5, 7.5))
    floor = bot + (DOCK_T if through else FLOOR)
    inner = SIZE - 2 * WALL
    s = s.cut(rbox(inner, inner, floor, 50, R - WALL).common(box(-50, -50, floor, 100, 100, -LID - floor)))
    for x in (-LID_X, LID_X):                                    # lid screw posts
        s = s.fuse(box(x - 3.8, 16.6, floor - .5, 7.6, 7.4, -LID - floor + .5).common(rbox(SIZE, SIZE, bot, h, R)))
        s = s.cut(cyl(x, 19.4, -LID - 6.5, 2.1, 7))              # M2.5 thread-forming
    s = s.cut(cyl(0, EAR_Y, bot - 1, 3.4, h + 2)).cut(cyl(0, FRONT_Y, -LID - 6.5, 2.1, 7))
    if through:
        s = s.cut(slot_cut(bot)).cut(pin_window(bot, DOCK_T + 1))
        s = s.cut(box(-SIZE / 2 - 1, -14, floor + 2.2, WALL + 2, 12, 5.2))  # plug of the CAN lead to the autopilot
        s = s.cut(box(SIZE / 2 - WALL - 1, 4.5, -LID - 5.5, WALL + 2, 8, 4.5))   # battery cable with plug
        for x, y in BOARD_HOLES:                                             # M2 x 4 screws into 1.6 mm holes hold the board
            s = s.fuse(cyl(x, y, floor - .5, 4.4, BOARD_GAP + .5)).cut(cyl(x, y, floor + BOARD_GAP - 2.7, 1.6, 3))
    else:
        s = s.cut(cyl(0, EAR_Y, bot - 1, 6.2, 4.0))              # head of the lock screw
    if kind == "S":
        s = s.cut(cyl(*CAM, bot - 1, 9, 5)).cut(rbox(12, 8.4, bot - 1, 5, 1, *TOF_WINDOW))   # window: 55.5 x 61 degree free zone of the maker, 5.5 mm away
        for x, y in S_HOLES:                                             # M2 x 4 screws
            s = s.fuse(cyl(x, y, floor - .5, 4.4, S_GAP + .5)).cut(cyl(x, y, floor + S_GAP - 3, 1.6, 4))
        for y in (-12, 12): s = s.cut(rbox(16, 2, bot - 1, 5, .9, 0, y))
    if kind == "A":
        s = s.cut(box(SIZE / 2 - WALL - 1, -7, -LID - 7, WALL + 2, 14, 5))          # motor and encoder leads
        for y in range(-15, 16, 6): s = s.cut(rbox(26, 2, bot - 1, 5, .9, 0, y))    # cooling slots
    return s.removeSplitter()

def leg(drop=45.0, half=8.5, thick=20.0):
    """Drone leg, 14 mm taller than the first one and thicker to keep its strength."""
    p = [(-half, -1), (half, -1), (half, -12), (half + 8, 2 - drop), (half + 8, -drop), (half - 8.5, -drop), (half - 8.5, 2 - drop), (-half, -12)]
    c = prism(p, -thick / 2, thick)
    ears = box(-16.5, -thick / 2, -7, 33, thick, 7)
    s = ears.fuse(c).removeSplitter()
    for x in (-12, 12): s = s.cut(cyl(x, 0, -8, 3.4, 9))
    return s

# ---- hosts on the ground ----
MOT_D, MOT_H = 63.0, 30.7     # GM5208 size with encoder; the hole pattern must be read from the real motor
def slots(z0, h, r0=8, r1=16):
    out = []
    for a in (0, 90, 180, 270):
        o = box(r0, -1.7, z0, r1 - r0, 3.4, h).fuse(cyl(r0, 0, z0, 3.4, h)).fuse(cyl(r1, 0, z0, 3.4, h))
        o.rotate(V(0, 0, 0), V(0, 0, 1), a + 45); out.append(o)
    return out
def host_plate(w, l, cx):
    s = rbox(w, l, 0, 6, 8, cx, 0)
    for x in (-GRID / 2, GRID / 2):
        for y in (-GRID / 2, GRID / 2):
            s = s.cut(cyl(x, y, -1, 3.4, 8)).cut(cyl(x, y, -1, 6.4, 3.6))
    s = s.cut(box(-18, -4, 3, 36, 8, 4)).cut(box(14, -4, 3, 30, 8, 4))   # wire channel under the dock
    s = s.cut(cyl(0, EAR_Y, 1.5, 4.2, 5))
    return s
def turntable_base():
    s = host_plate(160, 90, 48)
    s = s.fuse(cyl(85, 0, 6, 72, 14)).cut(cyl(85, 0, 10, 64, 20))
    for o in slots(-1, 20): o.translate(V(85, 0, 0)); s = s.cut(o)
    s = s.cut(cyl(85, 0, -1, 40, 5))                             # room for the motor's screw heads under the base
    return s.cut(box(40, -5, 10, 20, 10, 20)).removeSplitter()
def turntable_top():
    s = cyl(0, 0, 0, 70, 4)
    for o in slots(-1, 9): s = s.cut(o)
    s = s.fuse(box(-28, -20, 0, 56, 6, 46))                     # wall behind the motor screws, so all four can be reached
    s = s.cut(cyl(0, 0, -1, 10, 9))
    for x in (-22, 22):
        for z in (14, 38): s = s.cut(cyl(x, -21, z, 3.4, 10, V(0, 1, 0)))
    return s.removeSplitter()
def antenna_panel():
    return box(-75, -26, 0, 150, 6, 150).cut(box(-72, -27, 3, 144, 2, 144))
def joint_base():
    s = host_plate(150, 90, 43).fuse(rbox(10, 90, 0, 6, 4, 113, 0))
    up = box(66, -40, 0, 8, 80, 100)
    e = [e for e in up.Edges if abs(e.tangentAt(e.FirstParameter).x) > .99 and e.CenterOfMass.z > 90]
    s = s.fuse(up.makeFillet(24, e))
    for y in (-37, 31):
        w = Part.makePolygon([V(74, y, 6), V(108, y, 6), V(74, y, 62), V(74, y, 6)])
        s = s.fuse(Part.Face(w).extrude(V(0, 6, 0)))
    for o in slots(-1, 10):
        o.rotate(V(0, 0, 0), V(0, 1, 0), 90); o.translate(V(66, 0, 62)); s = s.cut(o)
    return s.cut(cyl(65, 0, 62, 12, 10, V(1, 0, 0))).removeSplitter()
def joint_link(length=120.0):
    s = cyl(0, 0, 0, 44, 6).fuse(cyl(length, 0, 0, 24, 6)).fuse(prism([(0, 0), (length, 0), (length, 6), (0, 6)], -9, 18))
    for o in slots(-1, 9): s = s.cut(o)
    return s.cut(cyl(length, 0, -1, 8.4, 9)).cut(rbox(60, 8, -1, 9, 3.9, 62, 0)).cut(cyl(0, 0, -1, 10, 9)).removeSplitter()

def screw(length, head="flat", d=3.0):
    if head == "cap" and d != 3: return cyl(0, 0, 0, d, length).fuse(cyl(0, 0, -d, 1.83 * d, d))
    if head == "flat": return cyl(0, 0, 0, 3, length).fuse(Part.makeCone(3.0, 1.5, 1.7))
    return cyl(0, 0, 0, 3, length).fuse(cyl(0, 0, -3, 5.5, 3))

def at(s, x=0, y=0, z=0, rot=()):
    s = s.copy()
    for ax, a in rot: s.rotate(V(0, 0, 0), V(*ax), a)
    s.translate(V(x, y, z)); return s

def module(kind, z):
    """Shell and lid with the shoulder at height z, and simple blocks for the boards."""
    out = [(f"{kind} shell", shell(kind), "module"+kind), (f"{kind} lid", lid(), "lid")]
    for x in (-LID_X, LID_X): out.append(("Lid screw head M2.5", cyl(x, 19.4, -.2, 4.6, 2.5), "metal"))
    h = HEIGHT[kind]
    if kind == "A": out.append(("Motor controller 38x38x9", box(-19, -21.8, -h + FLOOR + .8, 38, 38, 9), "board"))
    if kind == "S":
        out.append(("Sensor board", rbox(44, 36.8, -h + FLOOR + S_GAP, 1.6, 3, 0, -3.4), "board"))
        out.append(("Camera", cyl(*CAM, -h + 1.15, 8, 5.85), "dark")); out.append(("Distance sensor", box(6.3, -1.515, -h + 5.48, 6.4, 3.03, 1.5), "dark"))
    if kind == "P": out.append(("Power board", box(-20, -21, -h + DOCK_T + BOARD_GAP, 40, 36, 1.6), "board")); out.append(("Coil", box(13.1, -9, -h + DOCK_T + BOARD_GAP + 1.6, 6, 6, 4.5), "dark"))
    return [(n, at(s, z=z), c) for n, s, c in out]

def drone():
    d = Part.Shape(); d.read(DRONE)
    out, raised = [], []
    for i, s in enumerate(d.Solids):
        b = s.BoundBox; dims = sorted(round(x, 1) for x in (b.XLength, b.YLength, b.ZLength))
        if dims == [31.0, 34.6, 34.6] or dims == [5.5, 5.5, 43.0]: continue     # old legs and old stack screws
        # battery deck and everything on it sit 5 mm higher than on the first drone, on 30 mm posts: the long screws must not reach the battery
        if dims == [5.0, 5.0, 25.0]: s = cyl(b.Center.x, b.Center.y, b.ZMin, 5, 25 + DECK_UP).cut(cyl(b.Center.x, b.Center.y, b.ZMin - 1, 3.05, 9)).cut(cyl(b.Center.x, b.Center.y, b.ZMin + 17 + DECK_UP, 3.05, 9)); raised.append("post")
        elif b.ZMin > 38 and abs(b.Center.x) < 45 and abs(b.Center.y) < 45: s = s.translated(V(0, 0, DECK_UP)); raised.append("deck")
        out.append((f"drone {i}", s, "drone"))
    assert raised.count("post") == 4 and raised.count("deck") in (7, 8), raised
    for a in (45, 135, 225, 315): out.append((f"Tall leg {a}", at(leg(), 65, 0, 3, ()), "leg", a))
    fixed = []
    for o in out:
        if len(o) == 4:
            s = o[1].copy(); s.rotate(V(0, 0, 0), V(0, 0, 1), o[3]); fixed.append((o[0], s, "leg"))
        else: fixed.append(o)
    # the ear (+y) points to the rear of the drone; the front is -y
    fixed.append(("Dock", dock(), "dock"))
    for x in (-GRID / 2, GRID / 2):
        for y in (-GRID / 2, GRID / 2): fixed += [("Stack screw M3x45 flat", at(screw(45), x, y, -WEB), "metal"), ("Soft screw cap", cyl(x, y, 38.6, 5.5, 6.2).cut(cyl(x, y, 38, 3.05, 5.2)), "dark")]
    fixed += module("P", -DOCK_T) + module("S", -DOCK_T - HEIGHT["P"])
    fixed.append(("Lock screw M3x30", at(screw(30, "cap"), 0, EAR_Y, -DOCK_T - 30 + 3), "metal"))
    return fixed

def ground(parts, z=6):
    """Turn a dock and its modules upside down and set them on a plate of height z."""
    out = []
    for n, s, c in parts:
        s = s.copy(); s.rotate(V(0, 0, 0), V(0, 1, 0), 180); s.translate(V(0, 0, z)); out.append((n, s, c))
    return out

def ground_stack():
    p = [("Dock", dock(), "dock")] + module("P", -DOCK_T) + module("A", -DOCK_T - HEIGHT["P"])
    p.append(("Lock screw M3x35", at(screw(35, "cap"), 0, EAR_Y, -DOCK_T - 32 + 3), "metal"))
    return ground(p)
def motor(x0=0): return [("Motor GM5208 stator", cyl(0, 0, 0, MOT_D, 9), "metal"), ("Motor GM5208 rotor", cyl(0, 0, 9.5, MOT_D, MOT_H - 9.5), "dark")]

def turntable():
    p = [("Turntable base", turntable_base(), "host")] + ground_stack()
    p += [(n, at(s, 85, 0, 10), c) for n, s, c in motor()]
    p.append(("Turntable top", at(turntable_top(), 85, 0, 10 + MOT_H), "leg"))
    return p + [("Antenna panel 150x150", at(antenna_panel(), 85, 0, 10 + MOT_H + 8), "panel")]
def joint(angle=-35):
    p = [("Joint base", joint_base(), "host")] + ground_stack()
    r = [((0, 1, 0), -90)]
    p += [(n, at(s, 66, 0, 62, r), c) for n, s, c in motor()]
    l = at(joint_link(), rot=[((0, 0, 1), 90 + angle)] + r)
    l.translate(V(66 - MOT_H, 0, 62)); p.append(("Link 120 mm", l, "leg"))
    return p

PRINT = {"dock_x1": dock, "lid_x3": lid, "shell_power": lambda: shell("P"), "shell_sensor": lambda: shell("S"), "shell_actuation": lambda: shell("A"),
         "drone_leg_tall_x4": leg, "turntable_base": turntable_base, "turntable_top": turntable_top, "joint_base": joint_base, "joint_link": joint_link}

def clash(parts):
    bad, n = [], 0
    for i, (na, a, _) in enumerate(parts):
        for nb, b, _ in parts[i + 1:]:
            if na.startswith("drone") and nb.startswith("drone") or not a.BoundBox.intersect(b.BoundBox): continue
            n += 1; v = a.common(b).Volume
            if v > .05: bad.append((na, nb, round(v, 2)))
    return n, bad

if __name__ == "__main__":
    rep = {"parts": {}, "assemblies": {}}
    for name, f in PRINT.items():
        s = f(); b = s.BoundBox
        m = MeshPart.meshFromShape(Shape=s, LinearDeflection=.05, AngularDeflection=.25); m.write(f"{HERE}/stl/{name}.stl"); s.exportStep(f"{HERE}/step/{name}.step")
        rep["parts"][name] = {"valid": s.isValid(), "solids": len(s.Solids), "closed": m.isSolid(), "cm3": round(s.Volume / 1000, 2), "size": [round(x, 1) for x in (b.XLength, b.YLength, b.ZLength)]}
        print(name, rep["parts"][name], flush=True)
    os.makedirs(f"{HERE}/view", exist_ok=True)
    for name, f in {"drone": drone, "turntable": turntable, "joint": joint}.items():
        p = f(); n, bad = clash(p); rep["assemblies"][name] = {"parts": len(p), "pairs_tested": n, "overlaps": bad}
        if name == "drone":
            low = min(s.BoundBox.ZMin for n_, s, c in p if c.startswith("module") or n_.startswith("Lock")); feet = min(s.BoundBox.ZMin for n_, s, c in p if c == "leg")
            legs = [s for _, s, c in p if c == "leg"]; mods = [s for n_, s, c in p if c.startswith("module") or c == "lid"]
            rep["leg_gap_mm"] = round(min(a.distToShape(b)[0] for a in legs for b in mods), 2)
            hit = 0
            for step in range(0, 81, 8):                       # slide the stack out to the front
                for m_ in mods:
                    t = m_.translated(V(0, -step, 0))
                    hit += sum(t.common(o).Volume > .05 for n_, o, c in p if (c in ("leg", "dock", "metal", "drone")) and not n_.startswith("Lock") and t.BoundBox.intersect(o.BoundBox))
            rep["slide_out_collisions"] = hit
            back = at(lid(), z=-DOCK_T, rot=[((0, 0, 1), 180)]); d0 = dock()
            rep["reversed_module_stops_mm_before_home"] = next(k for k in range(0, 60) if back.translated(V(0, -k, 0)).common(d0).Volume < .05)
            rep["ground_clearance_mm"] = round(low - feet, 2)
        print(name, rep["assemblies"][name], flush=True)
        Part.makeCompound([s for _, s, _ in p]).exportStep(f"{HERE}/step/assembly_{name}.step")
        meshes = []
        for n_, s, c in p:
            v, t = s.tessellate(.12); meshes.append({"n": n_, "c": c, "v": [round(q, 2) for a in v for q in a], "i": [q for a in t for q in a]})
        json.dump(meshes, open(f"{HERE}/view/{name}.json", "w"))
    json.dump(rep, open(f"{HERE}/check_report.json", "w"), indent=1)
    print({k: v for k, v in rep.items() if k not in ("parts", "assemblies")})
