import re,uuid,os,json
from parts import P
from layout import L as AT,FLAGS,TITLES
import heapq
K="C:/Program Files/KiCad/10.0/share/kicad/symbols/";H=os.path.dirname(os.path.abspath(__file__))
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,"module-s/"+s));ROOT=U("root")
def blk(t,i):
    d=0;q=False
    for j in range(i,len(t)):
        ch=t[j]
        if ch=='"' and t[j-1]!='\\': q=not q
        if not q:
            d+=(ch=='(')-(ch==')')
            if d==0:return t[i:j+1]
cache={}
def load(lib,n):
    f=f"{H}/lib/module_s.kicad_sym" if lib=="module_s" else K+lib+".kicad_sym"
    t=cache.setdefault(lib,open(f,encoding="utf8").read());b=blk(t,t.index(f'(symbol "{n}"'))
    m=re.search(r'\(extends "([^"]+)"\)',b)
    if m:
        p=load(lib,m.group(1))
        props={re.match(r'\(property "([^"]+)"',x).group(1):x for x in (blk(b,i.start()) for i in re.finditer(r'\(property ',b))}
        for i in reversed([i.start() for i in re.finditer(r'\(property ',p)]):
            x=blk(p,i);k=re.match(r'\(property "([^"]+)"',x).group(1)
            if k in props:p=p[:i]+props[k]+p[i+len(x):]
        b=p.replace(f'"{m.group(1)}',f'"{n}')
    return b
def pins(b): return [(float(x),float(y),int(float(an)),num) for x,y,an,num in re.findall(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]*)"',b,re.S)]
G=1.27;sn=lambda v:round(round(v/G)*G,2)
libs,out={},[];pw=0
def inst(lib,sym,ref,val,fp,x,y,rot,uu,pn,extra="",off=(2.54,-1.27),hide=False,just="left"):
    h="(hide yes)" if hide else ""
    libs.setdefault(f"{lib}:{sym}",load(lib,sym))
    ef=f'(effects (font (size 1.1 1.1)) (justify {just}))'
    return f'''(symbol (lib_id "{lib}:{sym}") (at {x} {y} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref[0] in "#H" or ref=="JP1" else "yes"}) (on_board yes) (dnp no) (uuid "{uu}")
 (property "Reference" "{ref}" (at {x+off[0]} {y+off[1]} 0) {"(hide yes)" if ref[0]=="#" else ""} {ef})
 (property "Value" "{val}" (at {x+off[0]} {y+off[1]+2.2} 0) {h} {ef})
 (property "Footprint" "{fp}" (at {x} {y} 0) (hide yes) (effects (font (size 1.27 1.27))))
 {extra}{" ".join(f'(pin "{n}" (uuid "{U(uu+str(n))}"))' for n in pn)}
 (instances (project "sensor_module" (path "/{ROOT}" (reference "{ref}") (unit 1)))))'''
def wire(x0,y0,x1,y1):out.append(f'(wire (pts (xy {x0} {y0}) (xy {x1} {y1})) (stroke (width 0) (type default)) (uuid "{U(f"w{x0},{y0},{x1},{y1}")}"))')
def power(net,x,y,dirn):
    global pw;pw+=1
    base={"GND":(0,1)}.get(net,(0,-1))
    rot={(0,1):{(0,1):0,(1,0):90,(0,-1):180,(-1,0):270},(0,-1):{(0,-1):0,(-1,0):90,(0,1):180,(1,0):270}}[base][dirn]
    dx,dy=dirn[0]*4.2,dirn[1]*4.2;pl="module_s" if net=="+3V3S" else "power";libs.setdefault(pl+":"+net,load(pl,net))
    j="right" if dirn[0]<0 else "left" if dirn[0]>0 else "center"
    side=dirn[0]!=0
    if side:dx,dy=(3.4 if dirn[0]>0 else -3.6-1.05*len(net)),.2
    s=inst(pl,net,f"#PWR{pw:03}",net,"",x,y,rot,U(f"p{pw}"),["1"],"",(dx,dy-2.2),just=j).replace("(justify center)","")
    if side:                                     # keep the net name horizontal; the ground symbol needs no name here
        a='(at %s %s 0)'%(x+dx,y+dy-2.2+2.2);assert a in s,(a,s[:600]);s=s.replace(a+"  (effects",a.replace(" 0)"," %d)"%(rot%180))+(" (hide yes)" if net=="GND" else "")+" (effects",1)
    out.append(s)
# --- symbols ---
rotp=lambda x,y,r:{0:(x,-y),90:(-y,-x),180:(-x,y),270:(y,x)}[r]          # library point to sheet offset
q=lambda v:int(round(v/G));term,block,soft,owner={},set(),set(),{}
def area(x0,y0,x1,y1,dst):
    for a in range(q(min(x0,x1)),q(max(x0,x1))+1):
        for b_ in range(q(min(y0,y1)),q(max(y0,y1))+1):dst.add((a,b_))
POWER=("GND","+5V","+3V3","+3V3S","+2V8","+1V2")
for ref,lib,sym,val,fp,nets,_,note in P:
    X,Y,rot=AT[ref];x,y=sn(X),sn(Y);b=load(lib,sym);ps=pins(b);N={str(k):v for k,v in nets.items()}
    assert set(N)=={p[3] for p in ps},ref
    pp=[(*rotp(a,b_,rot),n,rotp(*{0:(-1,0),180:(1,0),90:(0,-1),270:(0,1)}[an],rot)) for a,b_,an,n in ps]
    big=ref[0] in "UQJ";xs=[p[0] for p in pp] or [0];ys=[p[1] for p in pp] or [0]
    if big:
        rc=list(map(float,re.search(r'\(rectangle\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)',b).groups())) if ref[0]!="J" else [-1.27,max(p[1] for p in ps)+1.27,1.27,min(p[1] for p in ps)-1.27]
        (a0,b0),(a1,b1)=rotp(rc[0],rc[1],rot),rotp(rc[2],rc[3],rot);off=(max(a0,a1)-2 if ref in("U1","U4","U5","U7") else 16 if ref=="J1" else min(a0,a1),min(b0,b1)-4.4);area(x+min(a0,a1)+.5,y+min(b0,b1)+.5,x+max(a0,a1)-.5,y+max(b0,b1)-.5,block)
    else:
        flat=max(ys)-min(ys)<1;area(x-1.3,y-1.3,x+1.3,y+1.3,block);off=(-3,-4.8) if flat else (2.4,-1.1)
        if ref=="Y1":off=(3,-6)
        if ref=="D2":off=(4,-1.1)
    area(x+off[0],y+off[1]-1,x+off[0]+max(len(ref),len(val))*1.0,y+off[1]+3,soft)
    ex=f'(property "Note" "{note}" (at {x} {y} 0) (hide yes) (effects (font (size 1.27 1.27)))) ' if note else ""
    out.append(inst(lib,sym,ref,val,fp,x,y,rot,U(ref),[p[3] for p in ps],ex,off).replace(f"{y+off[1]} 0)",f"{y+off[1]} {rot%180})").replace(f"{y+off[1]+2.2} 0)",f"{y+off[1]+2.2} {rot%180})"));seen={}
    for px,py,num,d in pp:
        d=(int(round(d[0])),int(round(d[1])));x0,y0=round(x+px,2),round(y+py,2);net=N[num]
        if net is None:out.append(f'(no_connect (at {x0} {y0}) (uuid "{U(ref+num+"nc")}"))');block.add((q(x0),q(y0)));continue
        if (x0,y0) in seen:assert seen[(x0,y0)]==net;continue
        seen[(x0,y0)]=net
        for k in range(0,int(max(abs(px),abs(py))/G)):                       # the pin line itself
            if k<3:block.add((q(x0)-d[0]*k,q(y0)-d[1]*k))
        if net in POWER:
            x1,y1=round(x0+d[0]*G,2),round(y0+d[1]*G,2);wire(x0,y0,x1,y1);power(net,x1,y1,d);area(x1-1.3,y1-1.3,x1+1.3+d[0]*2,y1+1.3+d[1]*3,block);area(x0,y0,x1,y1,block)
        else:term.setdefault(net,[]).append(((q(x0),q(y0)),d))
for i,(net,(X,Y)) in enumerate(FLAGS):
    x,y=sn(X),sn(Y);out.append(inst("power","PWR_FLAG",f"#FLG{i+1:02}","PWR_FLAG","",x,y,0,U("f"+net),["1"],"",(-3,-5)));area(x-1,y-3,x+1,y-1,block)
    if net in POWER:wire(x,y,x,round(y+2.54,2));power(net,x,round(y+2.54,2),(0,1));area(x-1.3,y,x+1.3,y+6,block)
    else:term[net].append(((q(x),q(y)),(0,1)))
# --- wires: each net is joined on the 1.27 mm grid; crossings are allowed only straight over another wire ---
GX,GY=(q(14),q(406)),(q(36),q(262));used={}                                 # node -> {net: set of directions}
pinnode={t[0]:n for n,ts in term.items() for t in ts};near={}
for n,ts in term.items():
    for (a,b_),d in ts:near[(a+d[0],b_+d[1])]=n
DIR=[(1,0),(0,1),(-1,0),(0,-1)]
def grow(net,src,dst):
    """Shortest path with few bends from the set src to the set dst."""
    pq,best,prev=[],{},{};D=list(dst);hc={}
    def h(p):                                                                  # distance still to go, guides the search
        if p not in hc:hc[p]=min(abs(p[0]-d[0])+abs(p[1]-d[1]) for d in D)
        return hc[p]
    for s_ in src:
        for k in range(4):best[s_,k]=0;heapq.heappush(pq,(h(s_),s_,k,1))
    while pq:
        c_,p,k,first=heapq.heappop(pq)
        c_-=h(p)
        if c_>best[p,k]+1e-6:continue
        if p in dst:
            path=[p];st=(p,k)
            while st in prev:st=prev[st];path.append(st[0])
            return path
        for k2,(dx,dy) in enumerate(DIR):
            if (k2+2)%4==k and not first:continue
            here={n:v for n,v in used.get(p,{}).items() if n!=net}
            if here and k2!=k:continue                                         # no bend on top of another wire
            r=(p[0]+dx,p[1]+dy)
            if not(GX[0]<=r[0]<=GX[1] and GY[0]<=r[1]<=GY[1]):continue
            if r in pinnode and pinnode[r]!=net or r in block and r not in dst:continue
            if p in pinnode:
                ds=[d for t,d in term[net] if t==p]
                if ds and (dx,dy) not in ds:continue
            if r in dst and r in pinnode and (-dx,-dy) not in [d for t,d in term[net] if t==r]:continue
            other={n:v for n,v in used.get(r,{}).items() if n!=net};w=1+(0 if k2==k or first else 4)+(3 if r in soft else 0)+(6 if near.get(r,net)!=net else 0)
            if other:
                if any(any(e%2==k2%2 for e in v) for v in other.values()) or r in dst:continue
                w+=5
            for ox,oy in((dy,dx),(-dy,-dx)):                                   # keep some distance from parallel wires
                if any(n!=net and any(e%2==k2%2 for e in v) for n,v in used.get((r[0]+ox,r[1]+oy),{}).items()):w+=1.5
            if c_+w<best.get((r,k2),1e9):best[r,k2]=c_+w;prev[r,k2]=(p,k);heapq.heappush(pq,(c_+w+h(r),r,k2,0))
    return None
span=lambda ts:max(t[0][0] for t in ts)-min(t[0][0] for t in ts)+max(t[0][1] for t in ts)-min(t[0][1] for t in ts)
fail=[];order=["VIN_RAW","VIN","BUCK_SW","SDA","SCL"];order+=sorted((n for n in term if n not in order),key=lambda n:span(term[n]))
for net in order:
    ts=list(dict.fromkeys(t[0] for t in term[net]));tree={ts[0]};rest=set(ts[1:]);edges=set()
    while rest:
        path=grow(net,tree,rest)
        if path is None:fail.append((net,rest));break
        for a,b_ in zip(path,path[1:]):
            edges.add(tuple(sorted((a,b_))));k=DIR.index((b_[0]-a[0],b_[1]-a[1]))
            used.setdefault(a,{}).setdefault(net,set()).add(k);used.setdefault(b_,{}).setdefault(net,set()).add((k+2)%4)
        tree|=set(path);rest-=tree
    deg={}
    for a,b_ in edges:deg.setdefault(a,[]).append(b_);deg.setdefault(b_,[]).append(a)
    corner={p for p,v in deg.items() if len(v)!=2 or v[0][0]!=v[1][0] and v[0][1]!=v[1][1] or p in ts};runs=[]
    for p in sorted(corner):
        for d in DIR[:2]:
            if (p[0]+d[0],p[1]+d[1]) in deg[p]:
                r=(p[0]+d[0],p[1]+d[1])
                while r not in corner:r=(r[0]+d[0],r[1]+d[1])
                runs.append((p,r))
    for a,b_ in runs:wire(*(round(v*G,2) for v in(*a,*b_)))
    for p,v in deg.items():
        if len(v)>2:out.append(f'(junction (at {round(p[0]*G,2)} {round(p[1]*G,2)}) (diameter 0) (color 0 0 0 0) (uuid "{U(f"j{p}")}"))')
    def cost(r):                                                               # name on a long, free horizontal piece
        (a,b_),(c_,d)=r;L_=c_-a
        return (0 if b_==d and L_*G>len(net)*1.05+1 else 1, sum((x_,b_-1) in used or (x_,b_-1) in soft or (x_,b_-1) in block for x_ in range(a,a+int(len(net)*.9)+1)) if b_==d else 9,-L_)
    if runs:
        (a,b_),(c_,d)=min(runs,key=cost);out.append(f'(label "{net}" (at {round(a*G+(.0 if b_!=d else 0),2)} {round(b_*G,2)} {0 if b_==d else 90}) (effects (font (size 1.1 1.1)) (justify left bottom)) (uuid "{U("n"+net)}"))')
        if b_==d:area(a*G,(b_-1)*G,(a+len(net)*.85)*G,(b_-1)*G,soft)
print("nets joined by wires:",len(term)-len(fail),"not joined:",fail)
for t,x,y in TITLES:out.append(f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size 1.8 1.8) (bold yes)) (justify left)) (uuid "{U("t"+t)}"))')
L="\n".join(b.replace('(symbol "'+k.split(":",1)[1]+'"','(symbol "'+k+'"',1) for k,b in libs.items())
open(H+"/sensor_module.kicad_sch","w",encoding="utf8",newline="\n").write(f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A3")
(title_block (title "Module S: camera, distance and motion") (date "2026-12-26") (rev "0.1") (company "Reconfigurable module family") (comment 1 "Draft. Not built or tested."))
(lib_symbols
{L}
)
{chr(10).join(out)}
(sheet_instances (path "/" (page "1"))))
''')
open(H+"/sym-lib-table","w").write('(sym_lib_table (version 7) (lib (name "module_s")(type "KiCad")(uri "${KIPRJMOD}/lib/module_s.kicad_sym")(options "")(descr "")))\n')
open(H+"/fp-lib-table","w").write('(fp_lib_table (version 7) (lib (name "module_s")(type "KiCad")(uri "${KIPRJMOD}/lib/module_s.pretty")(options "")(descr "")))\n')
if not os.path.exists(H+"/sensor_module.kicad_pro"): json.dump({"meta":{"filename":"sensor_module.kicad_pro","version":3}},open(H+"/sensor_module.kicad_pro","w"))
print(len(P),"parts")
assert not fail
