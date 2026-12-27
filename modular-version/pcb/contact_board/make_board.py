"""Contact board: ten gold pads in the lid rail of a module. The spring pins of the power module slide over them.
Front = pad side, seen from above with the rear of the module at the top. Run with KiCad's Python: make_board.py"""
import pcbnew, os
H = os.path.dirname(os.path.abspath(__file__)); F = H + "/contact_board.kicad_pcb"; mm = pcbnew.FromMM
W, HT, PITCH = 36.4, 7.6, 3.6
NETS = ["GND", "GND", "V+", "V+", "EN", "5V", "CANH", "CANL", "ID", "GND"]
pt = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 - y))        # y to the rear
b = pcbnew.CreateEmptyBoard(); b.SetCopperLayerCount(2); nets = {}
for n in dict.fromkeys(NETS):
    i = pcbnew.NETINFO_ITEM(b, n); b.Add(i); nets[n] = i
d = b.GetDesignSettings(); d.SetBoardThickness(mm(1.6)); d.m_TrackMinWidth = mm(.2); d.m_MinClearance = mm(.2); d.m_ViasMinSize = mm(.55); d.m_MinThroughDrill = mm(.3); d.m_CopperEdgeClearance = mm(.25)
F_Cu, B_Cu = pcbnew.F_Cu, pcbnew.B_Cu
def pad(f, name, x, y0, y1, w, layer, net, paste=False):
    p = pcbnew.PAD(f); p.SetNumber(name); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD if paste else pcbnew.PAD_ATTRIB_CONN); p.SetShape(pcbnew.PAD_SHAPE_RECT); p.SetSize(pcbnew.VECTOR2I(mm(w), mm(y1 - y0)))
    s = pcbnew.LSET(); s.AddLayer(layer); s.AddLayer(pcbnew.F_Mask if layer == F_Cu else pcbnew.B_Mask)
    if paste: s.AddLayer(pcbnew.B_Paste)
    p.SetLayerSet(s); p.SetPosition(pt(x, (y0 + y1) / 2)); p.SetNet(nets[net]); f.Add(p)
def part(ref, val):
    f = pcbnew.FOOTPRINT(b); f.SetReference(ref); f.SetValue(val); f.SetPosition(pt(0, 0)); f.SetFPID(pcbnew.LIB_ID("", ref)); f.Reference().SetVisible(False); f.Value().SetVisible(False); b.Add(f); return f
def track(p, q, w, layer, net):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pt(*p)); t.SetEnd(pt(*q)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(nets[net]); b.Add(t)
def text(s, x, y, layer, h=.8):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(.13)); t.SetMirrored(layer == pcbnew.B_SilkS); b.Add(t)
con, wires, r1 = part("J1", "gold contacts"), part("J2", "wire pads"), part("R1", "22k, module A only")
r1.SetAttributes(pcbnew.FP_SMD)
for i, n in enumerate(NETS):
    x = round(PITCH * i - 16.2, 2)
    # the pins arrive from the rear: ground touches first and leaves last
    pad(con, str(i + 1), x, -1.9, 3.5 if n == "GND" else 2.6, 2.6 if i < 4 or i == 9 else 2.2, F_Cu, n)
    small = i >= 8                                                  # room for the resistor between contacts 9 and 10
    pad(wires, str(i + 1), x, .1 if small else -1.8, 1.8, 2.2, B_Cu, n)
    many = i < 4
    for dx in ((-.9, -.3, .3, .9) if many else (-.4, .4)):          # holes lie in front of the pins' path
        v = pcbnew.PCB_VIA(b); v.SetPosition(pt(x + dx, -2.75)); v.SetWidth(mm(.55)); v.SetDrill(mm(.3)); v.SetNet(nets[n]); b.Add(v)
        track((x + dx, -2.75), (x + dx, -1.6), .55, F_Cu, n)
        track((x + dx, -2.75), (x + dx, .4 if small else -1.5), .55, B_Cu, n)
    track((x + (-.9 if many else -.4), -2.75), (x + (.9 if many else .4), -2.75), .55, F_Cu, n); track((x + (-.9 if many else -.4), -2.75), (x + (.9 if many else .4), -2.75), .55, B_Cu, n)
for k, x, n, x0 in (("1", 13.75, "ID", 12.6), ("2", 15.05, "GND", 16.2)):          # 0402 resistor
    pad(r1, k, x, -1.4, -.7, .6, B_Cu, n, True); track((x, -1.05), (x0, -1.05), .4, B_Cu, n)
track((-16.2, 2.8), (16.2, 2.8), .9, B_Cu, "GND")                       # joins the three ground contacts
for x in (-16.2, -12.6, 16.2): track((x, 1.2), (x, 2.8), .9, B_Cu, "GND")
track((-9, -2.75), (-5.4, -2.75), .55, F_Cu, "V+"); track((-9, -2.75), (-5.4, -2.75), .55, B_Cu, "V+")
s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetStart(pt(-W / 2, HT / 2)); s.SetEnd(pt(W / 2, -HT / 2)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(.05)); b.Add(s)
for i, n in enumerate(NETS): text(n, PITCH * i - 16.2, 2.65, pcbnew.B_SilkS, .8)
pcbnew.SaveBoard(F, b); print("contact board written")
