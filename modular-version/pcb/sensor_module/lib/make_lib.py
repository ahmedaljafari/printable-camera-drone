"""Writes the project's own symbols and footprints (pin-outs from the makers' datasheets)."""
import os,re
H=os.path.dirname(os.path.abspath(__file__));K="C:/Program Files/KiCad/10.0/share/kicad/symbols/"
def blk(t,i):
    d=0;q=False
    for j in range(i,len(t)):
        ch=t[j]
        if ch=='"' and t[j-1]!='\\':q=not q
        if not q:
            d+=(ch=='(')-(ch==')')
            if d==0:return t[i:j+1]
def std(lib,n):
    t=open(K+lib+".kicad_sym",encoding="utf8").read();return blk(t,t.index(f'(symbol "{n}"'))
def pin(t,x,y,a,name,num,l=2.54): return f'(pin {t} line (at {x} {y} {a}) (length {l}) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))'
def sym(n,ref,fp,ds,desc,w,h,pins):
    p=lambda k,v,y,hide="":f'(property "{k}" "{v}" (at 0 {y} 0) {hide} (effects (font (size 1.27 1.27))))'
    return f'''(symbol "{n}" (exclude_from_sim no) (in_bom yes) (on_board yes) {p("Reference",ref,h+1.27)} {p("Value",n,-h-1.27)} {p("Footprint",fp,0,"(hide yes)")} {p("Datasheet",ds,0,"(hide yes)")} {p("Description",desc,0,"(hide yes)")}
 (symbol "{n}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{n}_1_1" {" ".join(pins)}))'''
left=[("input","I2C_RST","A1"),("input","LPn","A5"),("open_collector","INT","A3"),("bidirectional","SDA","C3"),("input","SCL","C4"),("open_collector","RSVD6","C2")]
tof=[pin(t,-12.7,6.35-2.54*i,0,n,k) for i,(t,n,k) in enumerate(left)]
tof+=[pin("power_in",-2.54,12.7,270,"AVDD","B1"),pin("power_in",0,12.7,270,"AVDD","B7"),pin("power_in",2.54,12.7,270,"IOVDD","A4")]
tof+=[pin("power_in" if k=="B4" else "passive",12.7,7.62-2.54*i,180,n,k) for i,(n,k) in enumerate([("PAD","B4"),("GND","C1"),("GND","C7"),("RSVD4","A2"),("RSVD1","A6"),("RSVD2","A7"),("RSVD3","C6")])]+[pin("no_connect",-12.7,-8.89,0,"RSVD5","C5")]
# controller: KiCad's symbol, second core-supply pin made passive because both pins are joined on the board
mcu=std("MCU_ST_STM32H5","STM32H563RITx")
for m in re.finditer(r'\(pin power_out',mcu):
    b=blk(mcu,m.start())
    if '(number "62"' in b:mcu=mcu.replace(b,b.replace("pin power_out","pin passive",1));break
imu=std("Sensor_Motion","LSM6DS3").replace('"LSM6DS3','"LSM6DSO')
for n in "23":                                                                 # unused bus pins, tied to ground as the maker asks
    b=next(x for x in (blk(imu,m.start()) for m in re.finditer(r"\(pin ",imu)) if f'(number "{n}"' in x);imu=imu.replace(b,re.sub(r"\(pin \w+","(pin passive",b,count=1))
S=[imu,sym("VL53L5CX","U","module_s:ST_VL53L5CX","https://www.st.com/resource/en/datasheet/vl53l5cx.pdf","Distance sensor 8 x 8 zones",10.16,10.16,tof),mcu,std("power","+3V3").replace("+3V3","+3V3S")]
open(H+"/module_s.kicad_sym","w",encoding="utf8").write('(kicad_symbol_lib (version 20241209) (generator "make_lib")\n'+"\n".join(S)+"\n)\n")
def fp(n,desc,pads,ex,attr,extra="",ry=None):
    x0,y0,x1,y1=ex
    t=lambda k,v,y,l:f'(property "{k}" "{v}" (at 0 {y} 0) (layer "{l}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
    rect=lambda l,w,g:f'(fp_rect (start {x0-g} {y0-g}) (end {x1+g} {y1+g}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))'
    open(f"{H}/module_s.pretty/{n}.kicad_mod","w").write(f'(footprint "{n}" (version 20241229) (generator "make_lib") (layer "F.Cu") (descr "{desc}") (attr {attr})\n{t("Reference","REF**",y0-1,"F.SilkS")}\n{t("Value",n,y1+1,"F.Fab")}\n'+"\n".join(pads)+f'\n{rect("F.CrtYd",.05,.0)}\n{rect("F.Fab",.1,-.25)}\n{extra})\n')
fp("WirePads_1x10_P2.54mm","Solder holes for the wires to the lid contacts",[f'(pad "{i+1}" thru_hole circle (at {round(2.54*i-11.43,2)} 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask"))' for i in range(10)],(-12.6,-1.15,12.6,1.15),"through_hole")
# VL53L5CX, DS13754 figures 21 and 22, seen from above: A1 is bottom right
pd=lambda k,x,y,w,h:f'(pad "{k}" smd rect (at {round(x,3)} {round(y,3)}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))'
T=[pd(f"{r}{c}",(4-c)*.75,1.05 if r=="A" else -1.05,.5,.5) for r in "AC" for c in range(1,8)]+[pd("B1",2.65,0,.5,.5),pd("B7",-2.65,0,.5,.5),pd("B4",0,0,2.316,1.2)]
T+=[f'(fp_circle (center 2.6 1.9) (end 2.75 1.9) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))']
fp("ST_VL53L5CX","ST VL53L5CX distance sensor, 6.4 x 3.03 x 1.52 mm, light source on the right, receiver on the left",T,(-3.45,-1.77,3.45,1.77),"smd",'(model "${KIPRJMOD}/lib/VL53L5CX.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
