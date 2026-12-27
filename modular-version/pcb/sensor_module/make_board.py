"""Places the parts, draws copper areas and writes the board. Run with KiCad's Python: make_board.py place <netlist>  |  import <session>"""
import pcbnew,sys,re,os,uuid,json
from parts import P
H=os.path.dirname(os.path.abspath(__file__));F=H+"/sensor_module.kicad_pcb";LIB="C:/Program Files/KiCad/10.0/share/kicad/footprints/"
mm=pcbnew.FromMM;O=(100,100);W,HT=44,36.8
pt=lambda x,y:pcbnew.VECTOR2I(mm(O[0]+x),mm(O[1]+y))
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,"module-s/"+s))
# seen from the parts side, which faces the ground: rear edge y = 0, x runs opposite to the module's own x (x = 22 - x_module, y = 15 - y_module)
AT=dict(H1=(2.4,2.4),H2=(41.6,2.4),H3=(2.4,34.4),H4=(41.6,34.4),J1=(22,2,180),F1=(30,6.6),
 D2=(11.5,6.3),U5=(17.3,8.4),C25=(12.6,9.3,90),JP1=(7.2,5.7),R15=(7.2,8.2),R1=(10.7,9.0),U2=(3.0,8.2),C9=(3.1,5.7),C10=(3.1,10.7),
 D1=(24.1,7.2),R2=(24,4.6),R3=(24,9.6),
 C1=(41.1,6.0),C2=(36,6.95,270),C3=(37.6,10.4,270),U1=(40.9,11.1,270),R4=(36,10.0),R5=(36,11.1),R6=(36,12.2),R8=(36,13.3),R7=(36,14.4),C6=(36,15.5),C5=(36,16.6),R9=(36,17.7),
 C4=(41.8,15.6),L1=(40.3,19.9,270),C7=(41.1,24.7),C8=(41.1,27.15),U3=(40.6,30.1),R10=(37.5,24.7),R11=(37.5,25.75),R12=(37.5,26.8),C11=(37.5,27.85),C12=(42.9,30.1,90),
 U4=(9.3,25.2,270),C15=(1.35,22,90),C13=(1.35,27,90),C16=(1.35,29.4,90),C17=(13.4,32.6),C18=(17,21.2,90),C14=(17,23.2,90),R13=(17,25.2,90),C19=(17,27.8,90),C20=(4.6,17.9),C21=(13.6,17.6),C22=(10.3,17.6),
 Y1=(4.3,14.6),C23=(7.6,14.5,90),C24=(7.6,12.4,90),R24=(9.6,32.6),J3=(10.5,35.15,90),R14=(6.6,34.0),D3=(6.6,35.6),
 U6=(12.5,15),C26=(12,12.3),C27=(14.9,12.4),U7=(19,14.3),C28=(22.2,13.2,90),C29=(22.2,15.4,90),R18=(17.6,11.9),R19=(19.7,11.9),R20=(18.4,16.7),R21=(16.5,14.6,90),
 U8=(19.9,19.8,90),U9=(19.9,24.3,90),C31=(22.7,18.7,90),C30=(22.7,20.9,90),C33=(22.7,23.1,90),R16=(20,27.4),R17=(20,28.5),C34=(27,28.6),C32=(31,28.6),R22=(33.5,28.6),R23=(24.5,28.6),
 J2=(28.5,32.2,180))
ZONES=[  # net, layer, corners, priority
 ("GND","F.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("GND","In1.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("GND","B.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),("+3V3","In2.Cu",[(0,0),(W,0),(W,HT),(0,HT)],0),
 ("/VIN","F.Cu",[(31.4,4.7),(40.4,4.7),(40.4,7.3),(42,7.5),(42,9.6),(41.1,9.6),(41.1,8),(38,7.5),(31.4,7.5)],5),
 ("/BUCK_SW","F.Cu",[(42.3,13),(43.6,13),(43.6,18.6),(37.4,18.6),(37.4,16.9),(42.0,16.9),(42.0,15),(42.3,15)],5),
 ("+3V3S","F.Cu",[(37.3,21),(43.5,21),(43.5,23.3),(40.4,23.3),(40.4,27),(41,28.2),(41,28.85),(38.8,28.85),(38.8,23.3),(37.3,23.3)],5),
 ("+3V3S","In2.Cu",[(8,11.3),(16.1,11.3),(16.1,16.3),(43.6,16.3),(43.6,28.8),(36.9,28.8),(36.9,26.95),(35.8,26.95),(35.8,28.8),(17.8,28.8),(17.8,17.4),(8,17.4)],3)]
VIAS=[("+3V3S",39.2,28.5),("+3V3S",39.95,28.5),("+3V3S",40.7,28.5),("GND",10.75,15),("GND",14.25,15)]
WIDE=[("/VIN_RAW",.6,(28.35,2),(27.4,4.2),(27.4,6.0)),("/VIN_RAW",.6,(25.81,2),(26.6,3.6),(27.4,4.2)),("/VIN",1.0,(32.6,6.6),(33.9,5.45),(36,5.45),(39.6,6)),("/VIN",.7,(39.6,6),(41.54,7.8)),("+3V3S",1.2,(40.0,22.2),(39.6,23.6),(39.6,27.15),(39.6,28.3))]
def netlist(f):
    t=open(f,encoding="utf8").read();N={}
    for b in re.split(r'\n\t\t\(net\b',t[t.index("(nets"):])[1:]:
        n=re.search(r'\(name "([^"]*)"',b).group(1)
        for r_,p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',b):N[r_,p]=n
    return N
MODELS={"Amphenol_F32R-1A7x1-11024_1x24-1MP_P0.5mm_Horizontal":"${KIPRJMOD}/lib/F32R_block.step","Fuse_Littelfuse-NANO2-451_453":"${KIPRJMOD}/lib/NANO2_block.step"}   # bodies missing in the library
def fill(b): pcbnew.ZONE_FILLER(b).Fill(b.Zones())
def place(nf):
    N=netlist(nf);b=pcbnew.CreateEmptyBoard();b.SetCopperLayerCount(4);nets={}
    for n in sorted(set(N.values())):
        ni=pcbnew.NETINFO_ITEM(b,n);b.Add(ni);nets[n]=ni
    ds=b.GetDesignSettings();ds.SetBoardThickness(mm(1.6));ds.m_TrackMinWidth=mm(.15);ds.m_MinClearance=mm(.13);ds.m_ViasMinSize=mm(.5);ds.m_MinThroughDrill=mm(.2);ds.m_CopperEdgeClearance=mm(.3);ds.m_HoleClearance=mm(.2)
    for ref,lib,sym,val,fp,_,_,note in P:
        l,n=fp.split(":");f=pcbnew.FootprintLoad(H+"/lib/module_s.pretty" if l=="module_s" else LIB+l+".pretty",n);assert f,fp
        f.SetFPID(pcbnew.LIB_ID(l,n));f.SetReference(ref);f.SetValue(val);f.SetPath(pcbnew.KIID_PATH("/"+U(ref)))
        a=AT[ref];b.Add(f);f.SetPosition(pt(*a[:2]));f.SetOrientationDegrees(a[2] if len(a)>2 else 0)
        for p in f.Pads():
            k=(ref,p.GetNumber())
            if k in N:p.SetNet(nets[N[k]])
        for fpn,mdl in MODELS.items():
            if n==fpn:
                mo=pcbnew.FP_3DMODEL();mo.m_Filename=mdl;f.Models().clear();f.Models().push_back(mo)
        if ref=="J3":f.Models().clear()                                    # holes only, no header fitted
        f.Value().SetVisible(False);q=f.Reference();q.SetTextSize(pcbnew.VECTOR2I(mm(.8),mm(.8)));q.SetTextThickness(mm(.12))
        if ref[0] in "RCH" or ref in("D3","JP1"):q.SetLayer(pcbnew.F_Fab)
    r=2.0;s=pcbnew.PCB_SHAPE(b);s.SetShape(pcbnew.SHAPE_T_RECT);s.SetStart(pt(0,0));s.SetEnd(pt(W,HT));s.SetLayer(pcbnew.Edge_Cuts);s.SetWidth(mm(.05));s.SetCornerRadius(mm(3));b.Add(s)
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
    p=json.load(open(H+"/sensor_module.kicad_pro",encoding="utf8"))
    base=dict(bus_width=12,clearance=.15,diff_pair_gap=.2,diff_pair_via_gap=.25,diff_pair_width=.2,line_style=0,microvia_diameter=.3,microvia_drill=.1,name="Default",pcb_color="rgba(0, 0, 0, 0.000)",priority=2147483647,schematic_color="rgba(0, 0, 0, 0.000)",track_width=.2,via_diameter=.5,via_drill=.25,wire_width=6)
    p["net_settings"]={"classes":[base,{**base,"name":"Power","track_width":.4,"priority":0}],"meta":{"version":4},"net_colors":None,"netclass_assignments":None,"netclass_patterns":[{"netclass":"Power","pattern":x} for x in ("/VIN","/VIN_RAW","+5V","+3V3S","/BUCK_SW","/LDO_3V3")]}
    p.setdefault("board",{}).setdefault("design_settings",{})["rules"]=dict(min_clearance=.13,min_track_width=.15,min_via_diameter=.45,min_via_annular_width=.1,min_through_hole_diameter=.2,min_hole_clearance=.2,min_hole_to_hole=.25,min_copper_edge_clearance=.3,min_resolved_spokes=1)
    json.dump(p,open(H+"/sensor_module.kicad_pro","w",encoding="utf8"),indent=1)
if __name__=="__main__":
    if sys.argv[1]=="place":
        place(sys.argv[2]);project();b=pcbnew.LoadBoard(F);fill(b);pcbnew.SaveBoard(F,b)
        # for the router: no surface ground copper (each ground pin needs its own via), both inner layers only for ground and the 3.3 V supplies, tracks 0.3 mm from the edge
        for z in list(b.Zones()):
            if z.GetNetname()=="GND" and z.GetLayer()!=pcbnew.In1_Cu:b.Remove(z)
        for d in b.GetDrawings():
            if d.GetLayer()==pcbnew.Edge_Cuts:d.SetStart(pt(.15,.15));d.SetEnd(pt(W-.15,HT-.15))
        b.SetLayerType(pcbnew.In1_Cu,pcbnew.LT_POWER);b.SetLayerType(pcbnew.In2_Cu,pcbnew.LT_POWER);print("dsn",pcbnew.ExportSpecctraDSN(b,sys.argv[3]))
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
