# Contact board

36.4 x 7.6 mm, 2 copper layers, 1.6 mm. KiCad 10. **Draft 0.1. Not built or tested.**

Ten gold contacts in the lid of a module. The spring pins of the module above press on them. Used in modules S and A. Module P has no contact board: its battery cable is soldered to J1 of its own board.

- Front: gold contacts. The three ground contacts are longer, so they touch first and separate last.
- Back: pads for the wires to the module's own board, with their names.
- R1 = 22 kohm, 1 %, **only for module A**. It tells module P that a motor controller is below. Module S has its own 10 kohm resistor, so leave R1 empty there.
- Order with **hard gold on the contacts** if possible. Thin standard gold (ENIG) wears faster when sliding.

`make_board.py` writes the board, `fabrication/` holds the Gerber and drill files. An electronics engineer must review it before ordering.
