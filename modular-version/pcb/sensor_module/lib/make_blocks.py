"""Simple 3D blocks for bodies that KiCad's library lacks. Run with FreeCAD's Python."""
import sys,os
FC="C:/Program Files/FreeCAD 1.1/";sys.path[:0]=[FC+"bin",FC+"Mod/Part",FC+"Mod/Import"]
import FreeCAD as A,Part
H=os.path.dirname(os.path.abspath(__file__));V=A.Vector
b=lambda x,y,z,x0,y0,z0=0:Part.makeBox(x,y,z,V(x0,y0,z0));cy=lambda d,x,y,z:Part.makeCylinder(d/2,1,V(x,y,z))
b(6.4,3.03,1.52,-3.2,-1.515).cut(cy(.51,-1.72,-.1,1.4)).cut(b(.72,.8,1,1.95,-.5,1.4)).exportStep(H+"/VL53L5CX.step")
b(17.4,5.4,2.0,-8.7,-2.7).exportStep(H+"/F32R_block.step")          # outline from the footprint, height 2 mm assumed
b(6.1,2.69,2.69,-3.05,-1.345).exportStep(H+"/NANO2_block.step")
