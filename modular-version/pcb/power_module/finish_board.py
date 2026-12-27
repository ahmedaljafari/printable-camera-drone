"""After routing: notes, readable markings, copper refill. Run with KiCad's Python: finish_board.py <session file>"""
import pcbnew,sys
import make_board as m
from parts import P
mm,to=pcbnew.FromMM,pcbnew.ToMM
def main(ses):
    b=pcbnew.LoadBoard(m.F);print("session read",pcbnew.ImportSpecctraSES(b,ses))
    for t in b.GetTracks():                                  # the router sometimes leaves hair-thin stubs
        if not isinstance(t,pcbnew.PCB_VIA) and t.GetWidth()<mm(.15):t.SetWidth(mm(.15))
    note={p[0]:p[7] for p in P}
    for f in b.GetFootprints():
        if note[f.GetReference()]:
            f.SetField("Note",note[f.GetReference()])
            for x in f.GetFields():
                if x.GetName()=="Note":x.SetVisible(False);x.SetLayer(pcbnew.F_Fab)
    def txt(s,x,y,ly=pcbnew.F_SilkS,h=.8,ang=0):
        t=pcbnew.PCB_TEXT(b);t.SetText(s);t.SetPosition(m.pt(x,y));t.SetLayer(ly);t.SetTextSize(pcbnew.VECTOR2I(mm(h),mm(h)));t.SetTextThickness(mm(h*.15));t.SetTextAngleDegrees(ang);t.SetMirrored(ly==pcbnew.B_SilkS);b.Add(t);return t
    B=pcbnew.B_SilkS
    for i,s in enumerate(["GND","GND","V+","V+","EN","5V","CANH","CANL","ID","GND"]): txt(s,3.8+3.6*i,17.1,B)
    txt("MODULE P  v0.1  DRAFT",20,28,B,1.4);txt("power + communication, not tested",20,30.6,B,.9)
    fixed=[txt("V+",32.1,4.35),txt("GND",25.3,4.35)]
    # keep-out boxes: pads, vias, and part bodies; then try places around each part for its name
    R=[];box=lambda q,g=.12:(to(q.GetLeft())-g,to(q.GetTop())-g,to(q.GetRight())+g,to(q.GetBottom())+g)
    for f in b.GetFootprints():
        for p in f.Pads():R.append(box(p.GetBoundingBox()))
        for s in f.GraphicalItems():
            if s.GetLayer() in(pcbnew.F_SilkS,):R.append(box(s.GetBoundingBox(),.08))
    for v in b.GetTracks():
        if isinstance(v,pcbnew.PCB_VIA):
            x,y=to(v.GetPosition().x),to(v.GetPosition().y);R.append((x-.2,y-.2,x+.2,y+.2))
    R+=[box(t.GetBoundingBox(),0) for t in fixed];moved=[]
    for f in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
        r=f.Reference()
        if r.GetLayer()!=pcbnew.F_SilkS:continue
        f.BuildCourtyardCaches();c=f.GetCourtyard(pcbnew.F_CrtYd).BBox();l,t,rr,bb=box(c,0);cx,cy=(l+rr)/2,(t+bb)/2
        r.SetTextAngleDegrees(0);r.SetKeepUpright(True);W=len(r.GetText())*.72;ok=False
        cand=[(cx+d,yy) for yy in(t-.3,bb+.3,t-.55,bb+.55) for d in(0,-1,1,-2,2,-3,3)]+[(xx,cy+d) for xx in(l-W/2-.15,rr+W/2+.15) for d in(0,-1,1,-2,2)]
        for x,y in cand:
            r.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y)));q=box(r.GetBoundingBox(),0)
            if q[0]<100.4 or q[1]<100.4 or q[2]>139.6 or q[3]>135.6:continue
            if all(q[2]<=a[0] or q[0]>=a[2] or q[3]<=a[1] or q[1]>=a[3] for a in R):R.append(q);ok=True;break
        if not ok:r.SetPosition(pcbnew.VECTOR2I(mm(cx),mm(cy)));r.SetLayer(pcbnew.F_Fab);moved.append(r.GetText())
    print("names only on the assembly drawing:",moved)
    m.fill(b);pcbnew.SaveBoard(m.F,b)
main(sys.argv[1])
