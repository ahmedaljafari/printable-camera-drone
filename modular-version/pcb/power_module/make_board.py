"""Places the parts, draws copper areas and writes the board. Run with KiCad's Python: make_board.py place <netlist>  |  import <session>"""
import pcbnew,sys,re,os,uuid,json
from parts import P
H=os.path.dirname(os.path.abspath(__file__));F=H+"/power_module.kicad_pcb";LIB="C:/Program Files/KiCad/10.0/share/kicad/footprints/"
mm=pcbnew.FromMM;O=(100,100);W,HT=40,36
pt=lambda x,y:pcbnew.VECTOR2I(mm(O[0]+x),mm(O[1]+y))
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,"module-p/"+s))
# x to the right, y to the front, seen from above; rear edge y = 0; contact row at y = 15
AT=dict(H1=(2.2,2.2),H2=(37.8,2.2),H3=(2.2,33.8),H4=(37.8,33.8),J1=(33.8,2.3,180),F1=(34.6,6.6,180),Q1=(26.5,7.6),D2=(20.2,7.45,90),U1=(13.6,7.2,180),J2=(20,15),
 C4=(19.4,12.2,0),C1=(16.2,12.3,180),C5=(17.3,2.6,90),TH1=(12.6,2.2),D1=(25.5,12.1),R1=(22.1,12.1,180),C8=(10.9,16.95),D3=(6.2,11.6,180),C7=(12.6,12.15,0),
 R2=(7.6,4.3,180),R4=(7.6,5.4,180),R8=(7.6,7.6),R9=(7.6,6.5,180),R3=(5.35,4.3,180),R5=(4.9,5.4,180),C6=(4.9,6.5),R6=(4.9,7.6),R7=(8.8,2.3),R12=(6.2,1.0),R13=(8.8,1.0),C10=(6.2,2.3),
 R10=(29.4,10.8),R11=(29.4,11.9),C9=(29.4,13),R27=(37.6,10.4),R28=(37.6,11.5),C29=(37.6,12.6),
 J3=(3.6,23,270),D4=(9.6,19.45,90),U6=(17.4,19.8,180),C28=(12.6,18.4,90),R24=(9.8,23.2,90),JP1=(9.8,26.6,90),
 U5=(17,29),Y1=(9.3,30.4,90),C25=(6.6,29.4,180),C26=(6.6,31.6,180),C20=(12.9,23.35),C24=(16,35),C21=(20.6,35),C22=(17.6,23.35),C23=(20.6,23.35),C27=(12.4,35),R23=(15.2,23.35),R29=(18.3,35),
 D5=(32.6,11.5),R26=(23.6,32.2),
 U2=(28.6,20.6),C2=(23.4,19.4,90),C3=(23.4,24.2,90),C11=(31.6,17.2),L1=(36.1,21),C14=(37.9,27,270),C15=(35.2,27,270),
 R16=(26.4,24.2),R17=(31.6,24.2,180),R18=(29,24.2),R14=(26.4,25.4),R15=(29,25.4),C13=(31.6,25.4,180),C12=(31.6,26.6),R19=(29,26.6,180),
 U3=(27.4,29.4,0),C16=(26.4,27.2),C17=(30.4,28.6,90),U4=(33.2,31.4),C18=(33.1,29.1),C19=(35.75,30.8,90),R20=(30.4,31,90),R21=(33.2,33.7),R22=(30.4,33.2,90),J4=(23.4,34.6,90),
 D6=(6.6,33.4),D7=(6.6,34.9),R30=(9.4,33.4),R31=(9.4,34.9))
ZONES=[  # net, layer, corners, priority
 ("GND","F.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("GND","In1.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("GND","B.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("+3V3","In2.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),
 ("/VIN_RAW","F.Cu",[(28.8,.6),(36.4,.6),(36.4,3.9),(39.6,3.9),(39.6,8.8),(35.0,8.8),(34.6,4.4),(28.8,4.2)],5),
 ("/VIN_FUSED","F.Cu",[(27.4,4.9),(33.6,4.9),(33.6,9.7),(27.4,9.9)],5),
 ("/VBAT","F.Cu",[(18.4,7),(22,7),(22,5),(25.4,5),(25.4,8.8),(22.8,8.8),(22.8,11.2),(19,11.2),(19,13.2),(16.2,13.2),(16.2,8.5),(18.4,8.5)],5),
 ("/VBAT","In2.Cu",[(15.5,4),(40,4),(40,26),(22.6,26),(22.6,22.6),(15.5,22.6)],3),
 ("/VOUT","F.Cu",[(9.7,8.6),(11.6,8.6),(11.6,10.7),(13,10.7),(13,13.6),(16,13.6),(16,16.6),(11.2,16.6),(11.2,17.4),(9.6,17.4),(9.6,13.3),(7,13.3),(7,10),(9.7,10)],5),
 ("/VOUT","B.Cu",[(9.4,12),(16,12),(16,16.6),(9.4,16.6)],5),
 ("/VBAT","F.Cu",[(22,20.2),(24.8,20.2),(24.8,19.4),(27.4,19.4),(27.4,20.5),(25.2,20.5),(25.2,27),(22,27)],5),
 ("/BUCK_SW","F.Cu",[(30.6,18),(34.6,18),(34.6,24),(32.8,24),(32.8,19.3),(30.6,19.3)],5),
 ("+5V","F.Cu",[(36.6,18),(39.6,18),(39.6,27),(33.8,27),(33.8,24.8),(36.6,24.8)],5)]
VIAS=[("/VBAT",22.5,9.6),("/VBAT",22.5,10.6),("/VBAT",21.7,10.6),("/VBAT",22.5,8.7),("/VBAT",24.9,26.2),("/VBAT",24.9,25.2),("/VBAT",24.9,24.2),("/VOUT",12.8,14),("/VOUT",12.8,15),("/VOUT",12.8,16)]
WIDE=[("/VOUT",1.6,(10.75,9.55),(10.9,11),(11,15)),("/VOUT",2.4,(11,15),(14.6,15)),("/VBAT",1.0,(22.3,6.9),(22.3,10.3),(17.6,10.3)),("/VIN_RAW",1.6,(33.8,2.3),(35.6,4.6),(37.6,6.6)),("/VBAT",.3,(25.89,25.4),(24.6,25.4))]
def netlist(f):
    t=open(f,encoding="utf8").read();N={}
    for b in re.split(r'\n\t\t\(net\b',t[t.index("(nets"):])[1:]:
        n=re.search(r'\(name "([^"]*)"',b).group(1)
        for r_,p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',b):N[r_,p]=n
    return N
MODELS={"HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias":"Package_SO.3dshapes/HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm.step"}   # body missing in the library
def fill(b): pcbnew.ZONE_FILLER(b).Fill(b.Zones())
def place(nf):
    N=netlist(nf);b=pcbnew.CreateEmptyBoard();b.SetCopperLayerCount(4);nets={}
    for n in sorted(set(N.values())):
        ni=pcbnew.NETINFO_ITEM(b,n);b.Add(ni);nets[n]=ni
    ds=b.GetDesignSettings();ds.SetBoardThickness(mm(1.6));ds.m_TrackMinWidth=mm(.15);ds.m_MinClearance=mm(.13);ds.m_ViasMinSize=mm(.5);ds.m_MinThroughDrill=mm(.2);ds.m_CopperEdgeClearance=mm(.3);ds.m_HoleClearance=mm(.2)
    for ref,lib,sym,val,fp,_,_,note in P:
        l,n=fp.split(":");f=pcbnew.FootprintLoad(H+"/lib/module_p.pretty" if l=="module_p" else LIB+l+".pretty",n);assert f,fp
        f.SetFPID(pcbnew.LIB_ID(l,n));f.SetReference(ref);f.SetValue(val);f.SetPath(pcbnew.KIID_PATH("/"+U(ref)))
        a=AT[ref];b.Add(f);f.SetPosition(pt(*a[:2]));f.SetOrientationDegrees(a[2] if len(a)>2 else 0)
        for p in f.Pads():
            k=(ref,p.GetNumber())
            if k in N:p.SetNet(nets[N[k]])
        for fpn,mdl in MODELS.items():
            if n==fpn:
                mo=pcbnew.FP_3DMODEL();mo.m_Filename="${KICAD10_3DMODEL_DIR}/"+mdl;f.Models().clear();f.Models().push_back(mo)
        f.Value().SetVisible(False);q=f.Reference();q.SetTextSize(pcbnew.VECTOR2I(mm(.8),mm(.8)));q.SetTextThickness(mm(.12))
        if ref[0] in "RCH" or ref in("D6","D7","JP1"):q.SetLayer(pcbnew.F_Fab)
    r=2.0;s=pcbnew.PCB_SHAPE(b);s.SetShape(pcbnew.SHAPE_T_RECT);s.SetStart(pt(0,0));s.SetEnd(pt(W,HT));s.SetLayer(pcbnew.Edge_Cuts);s.SetWidth(mm(.05));s.SetCornerRadius(mm(1.5));b.Add(s)
    for net,ly,pts,pr in ZONES:
        z=pcbnew.ZONE(b);z.SetLayer(b.GetLayerID(ly));z.SetNet(nets[net]);c=pcbnew.SHAPE_LINE_CHAIN()
        for x,y in pts:c.Append(pt(x,y))
        c.SetClosed(True);z.AddPolygon(c);z.SetAssignedPriority(pr);z.SetLocalClearance(mm(.2));z.SetMinThickness(mm(.2));z.SetThermalReliefGap(mm(.2));z.SetThermalReliefSpokeWidth(mm(.35))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if pr==5 else pcbnew.ZONE_CONNECTION_THERMAL);z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS);b.Add(z)
    for n,x,y in VIAS:
        v=pcbnew.PCB_VIA(b);v.SetPosition(pt(x,y));v.SetWidth(mm(.5));v.SetDrill(mm(.25));v.SetNet(nets[n]);b.Add(v)
    for net,w,*q in WIDE:                                         # reserved wide paths, the router may not cross them
        for p0,p1 in zip(q,q[1:]):
            t=pcbnew.PCB_TRACK(b);t.SetStart(pt(*p0));t.SetEnd(pt(*p1));t.SetWidth(mm(w));t.SetLayer(pcbnew.F_Cu);t.SetNet(nets[net]);t.SetLocked(True);b.Add(t)
    fill(b);pcbnew.SaveBoard(F,b)
def project():
    p=json.load(open(H+"/power_module.kicad_pro",encoding="utf8"))
    base=dict(bus_width=12,clearance=.15,diff_pair_gap=.2,diff_pair_via_gap=.25,diff_pair_width=.2,line_style=0,microvia_diameter=.3,microvia_drill=.1,name="Default",pcb_color="rgba(0, 0, 0, 0.000)",priority=2147483647,schematic_color="rgba(0, 0, 0, 0.000)",track_width=.2,via_diameter=.5,via_drill=.25,wire_width=6)
    p["net_settings"]={"classes":[base,{**base,"name":"Power","track_width":.4,"priority":0}],"meta":{"version":4},"net_colors":None,"netclass_assignments":None,"netclass_patterns":[{"netclass":"Power","pattern":x} for x in ("/VBAT","/VOUT","/VIN_*","+5V","/BUCK_SW","/5V_OUT")]}
    p.setdefault("board",{}).setdefault("design_settings",{})["rules"]=dict(min_clearance=.13,min_track_width=.15,min_via_diameter=.45,min_via_annular_width=.1,min_through_hole_diameter=.2,min_hole_clearance=.2,min_hole_to_hole=.25,min_copper_edge_clearance=.3,min_resolved_spokes=1)
    json.dump(p,open(H+"/power_module.kicad_pro","w",encoding="utf8"),indent=1)
if __name__=="__main__":
    if sys.argv[1]=="place":
        place(sys.argv[2]);project();b=pcbnew.LoadBoard(F);fill(b);pcbnew.SaveBoard(F,b)
        # for the router: no surface ground copper (each ground pin needs its own via), 3.3 V as real tracks, solid inner ground layer, tracks 0.3 mm from the edge
        for z in list(b.Zones()):
            if z.GetNetname()=="GND" and z.GetLayer()!=pcbnew.In1_Cu or z.GetNetname()=="+3V3":b.Remove(z)
        for d in b.GetDrawings():
            if d.GetLayer()==pcbnew.Edge_Cuts:d.SetStart(pt(.15,.15));d.SetEnd(pt(W-.15,HT-.15))
        b.SetLayerType(pcbnew.In1_Cu,pcbnew.LT_POWER);print("dsn",pcbnew.ExportSpecctraDSN(b,sys.argv[3]))
        # no holes in or touching solder pads: solder would drain into them
        t=open(sys.argv[3],encoding="utf8").read();k=[]
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(pcbnew.F_Cu):
                    q=p.GetBoundingBox();k.append('    (via_keepout "" (rect F.Cu %d %d %d %d))'%(round(pcbnew.ToMM(q.GetLeft())*1000),round(-pcbnew.ToMM(q.GetBottom())*1000),round(pcbnew.ToMM(q.GetRight())*1000),round(-pcbnew.ToMM(q.GetTop())*1000)))
        i=t.index("    (via \"");t=t[:i]+"\n".join(k)+"\n"+t[i:];t=t.replace("(clearance 200)","(clearance 150)").replace("_600:300_um","_500:250_um").replace("Cu 600)","Cu 500)")   # same spacing as the project rules, 0.5 mm holes pads with 0.25 mm drill
        d=re.findall(r'    \(padstack "Via\[0-3\]_500:250_um".*?\n    \)\n',t,re.S)
        if len(d)==2:t=t.replace(d[0],"",1)
        t=t.replace('"Via[0-3]_500:250_um" "Via[0-3]_500:250_um"','"Via[0-3]_500:250_um"')
        open(sys.argv[3],"w",encoding="utf8",newline="\n").write(t);print(len(k),"pads closed for holes")
    else:
        b=pcbnew.LoadBoard(F);print("ses",pcbnew.ImportSpecctraSES(b,sys.argv[2]));fill(b);pcbnew.SaveBoard(F,b)
