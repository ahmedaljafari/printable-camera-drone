"""Writes the project's own symbols and footprints (pin-outs from the makers' datasheets)."""
import os
H=os.path.dirname(os.path.abspath(__file__))
def pin(t,x,y,a,name,num,l=2.54): return f'(pin {t} line (at {x} {y} {a}) (length {l}) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))'
def sym(n,ref,fp,ds,desc,w,h,pins):
    p=lambda k,v,y,hide="":f'(property "{k}" "{v}" (at 0 {y} 0) {hide} (effects (font (size 1.27 1.27))))'
    return f'''(symbol "{n}" (exclude_from_sim no) (in_bom yes) (on_board yes) {p("Reference",ref,h+1.27)} {p("Value",n,-h-1.27)} {p("Footprint",fp,0,"(hide yes)")} {p("Datasheet",ds,0,"(hide yes)")} {p("Description",desc,0,"(hide yes)")}
 (symbol "{n}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{n}_1_1" {" ".join(pins)}))'''
S=[sym("TPS2553DBV","U","Package_TO_SOT_SMD:SOT-23-6","https://www.ti.com/lit/ds/symlink/tps2553.pdf","Current-limited 5 V switch, enable active high",7.62,5.08,
 [pin("power_in",-10.16,2.54,0,"IN",1),pin("power_in",0,-7.62,90,"GND",2),pin("input",-10.16,-2.54,0,"EN",3),pin("open_collector",10.16,-2.54,180,"~{FAULT}",4),pin("passive",10.16,0,180,"ILIM",5),pin("power_out",10.16,2.54,180,"OUT",6)]),
 sym("AO4485","Q","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","https://www.aosmd.com/res/datasheets/AO4485.pdf","P-channel transistor 40 V, reverse battery protection",5.08,5.08,
 [pin("passive",7.62,2.54,180,"S",1),pin("passive",7.62,0,180,"S",2),pin("passive",7.62,-2.54,180,"S",3),pin("input",0,-7.62,90,"G",4)]+[pin("passive",-7.62,3.81-2.54*i,0,"D",5+i) for i in range(4)])]
open(H+"/module_p.kicad_sym","w").write('(kicad_symbol_lib (version 20241209) (generator "make_lib")\n'+"\n".join(S)+"\n)\n")
def fp(n,desc,pads,ex):
    t=lambda k,v,y,l:f'(property "{k}" "{v}" (at 0 {y} 0) (layer "{l}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
    ps="\n".join(f'(pad "{i}" thru_hole circle (at {x} {y}) (size {d} {d}) (drill {h}) (layers "*.Cu" "*.Mask"))' for i,x,y,d,h in pads)
    x0,y0,x1,y1=ex
    rect=lambda l,w,g:f'(fp_rect (start {x0-g} {y0-g}) (end {x1+g} {y1+g}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))'
    open(f"{H}/module_p.pretty/{n}.kicad_mod","w").write(f'(footprint "{n}" (version 20241229) (generator "make_lib") (layer "F.Cu") (descr "{desc}") (attr through_hole)\n{t("Reference","REF**",y0-1,"F.SilkS")}\n{t("Value",n,y1+1,"F.Fab")}\n{ps}\n{rect("F.CrtYd",.05,.0)}\n{rect("F.Fab",.1,-.1)})\n')
fp("WirePads_1x04_P3.4mm","Solder pads for 20 AWG wires",[(i+1,3.4*i,0,2.7,1.4) for i in range(4)],(-1.45,-1.45,11.65,1.45))
fp("SpringPins_1x10_P3.6mm","Mill-Max 0906-1-15-20-75-14-11-0 spring pins, fitted from below, tail 0.43 mm",[(i+1,round(3.6*i-16.2,2),0,*((2.6,.6) if i<4 or i==9 else (2.0,.6))) for i in range(10)],(-17.6,-1.4,17.6,1.4))
