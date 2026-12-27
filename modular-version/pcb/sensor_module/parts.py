"""One list for the whole board of module S: reference, symbol, value, footprint, nets, note."""
R4,C4="Resistor_SMD:R_0402_1005Metric","Capacitor_SMD:C_0402_1005Metric"
C12,C06="Capacitor_SMD:C_1206_3216Metric","Capacitor_SMD:C_0603_1608Metric"
P=[]   # ref, lib, symbol, value, footprint, {pin: net}, sheet place (see layout.py), note
def a(ref,lib,sym,val,fp,nets,note=""): P.append((ref,lib,sym,val,fp,nets,None,note))
def r(ref,val,n1,n2,note=""): a(ref,"Device","R",val,R4,{1:n1,2:n2},note)
def c(ref,val,n1,n2="GND",fp=C4,note=""): a(ref,"Device","C",val,fp,{1:n1,2:n2},note)
NC=None;S5="Package_TO_SOT_SMD:SOT-23-5"
# 1 module contacts and protection
a("J1","Connector_Generic","Conn_01x10","Module contacts","module_s:WirePads_1x10_P2.54mm",{1:"GND",2:"GND",3:"VIN_RAW",4:"VIN_RAW",5:"EN_PIN",6:"+5V",7:"CANH",8:"CANL",9:"ID_PIN",10:"GND"},"wires to the gold pads in the lid, same numbers as the common connector")
a("F1","Device","Fuse","1A","Fuse:Fuse_Littelfuse-NANO2-451_453",{1:"VIN_RAW",2:"VIN"},"Littelfuse 0451001")
r("R1","10k","ID_PIN","GND","shows that a module is present")
r("R2","10k","EN_PIN","EN_MCU"); r("R3","100k","EN_MCU","GND")
a("D1","Diode","BAT54S","BAT54S","Package_TO_SOT_SMD:SOT-23",{1:"GND",2:"+3V3",3:"EN_PIN"},"protects the controller if EN touches V+")
# 2 supply from V+ for the sensors
a("U1","Regulator_Switching","LM5164DDA","LM5164DDA","Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias",{1:"GND",2:"VIN",3:"BUCK_EN",4:"BUCK_RON",5:"BUCK_FB",6:NC,7:"BUCK_BST",8:"BUCK_SW",9:"GND"},"3.3 V, 1 A, 300 kHz")
c("C1","4.7u 50V","VIN",fp=C12); c("C2","4.7u 50V","VIN",fp=C12); c("C3","100n 50V","VIN")
r("R4","909k","VIN","BUCK_EN"); r("R5","100k","BUCK_EN","GND"); r("R6","27.4k","BUCK_RON","GND")
c("C4","2.2n 50V","BUCK_BST","BUCK_SW")
a("L1","Device","L","33uH","Inductor_SMD:L_Bourns_SRN6045TA",{1:"BUCK_SW",2:"+3V3S"},"SRN6045TA-330M")
r("R7","174k","+3V3S","BUCK_FB"); r("R8","100k","BUCK_FB","GND")
r("R9","140k","BUCK_SW","BUCK_RIP"); c("C5","3.3n","BUCK_RIP","+3V3S"); c("C6","220p C0G","BUCK_RIP","BUCK_FB")
c("C7","22u 16V","+3V3S",fp=C12); c("C8","22u 16V","+3V3S",fp=C12)
# 3 small 3.3 V supply for recognition, and the choice between the two
a("U2","Regulator_Linear","TLV75533PDBV","TLV75533PDBV",S5,{1:"+5V",2:"GND",3:"+5V",4:NC,5:"LDO_3V3"})
c("C9","1u","+5V"); c("C10","1u","LDO_3V3")
a("U3","Power_Management","TPS2116DRL","TPS2116DRL","Package_TO_SOT_SMD:SOT-583-8",{1:"GND",2:"+3V3",7:"+3V3",3:"+3V3S",4:"MUX_SEL",5:"+3V3S",6:"LDO_3V3",8:"SENS_OK"},"takes the sensor supply when it is present, otherwise the small supply")
r("R10","187k","+3V3S","MUX_SEL"); r("R11","100k","MUX_SEL","GND"); r("R12","10k","+3V3","SENS_OK","low while the sensors have no supply")
c("C11","1u","+3V3S"); c("C12","10u 10V","+3V3",fp=C06)
# 4 controller
used={1:"+3V3",13:"+3V3",19:"+3V3",32:"+3V3",48:"+3V3",64:"+3V3",12:"GND",18:"GND",31:"GND",47:"GND",63:"GND",30:"VCAP",62:"VCAP",
 5:"OSC_IN",6:"OSC_OUT",7:"NRST",60:"BOOT0",46:"SWDIO",49:"SWCLK",44:"CAN_RX",45:"CAN_TX",
 37:"CAM_D0",38:"CAM_D1",39:"CAM_D2",40:"CAM_D3",52:"CAM_D4",58:"CAM_D5",61:"CAM_D6",56:"CAM_D7",20:"CAM_HREF",22:"CAM_PCLK",59:"CAM_VSYNC",41:"XCLK_MCU",10:"CAM_RST",11:"CAM_PWDN",
 29:"SCL",33:"SDA",8:"TOF_INT",9:"TOF_LPN",14:"TOF_RST",15:"EN_MCU",16:"SENS_OK",
 34:"IMU_SCK",35:"IMU_MISO",36:"IMU_MOSI",27:"IMU_CS",26:"IMU_INT",24:"LED_OK"}
a("U4","module_s","STM32H563RITx","STM32H563RIT6","Package_QFP:LQFP-64_10x10mm_P0.5mm",{**{i:NC for i in range(1,65)},**used},"camera input and CAN FD")
c("C13","2.2u","VCAP"); c("C14","2.2u","VCAP")
for i in range(15,19): c(f"C{i}","100n","+3V3")
c("C19","4.7u","+3V3",fp=C06); c("C20","1u","+3V3",note="analog supply pin"); c("C21","100n","+3V3",note="backup supply pin"); c("C22","100n","NRST")
a("Y1","Device","Crystal_GND24","16MHz","Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",{1:"OSC_IN",2:"GND",3:"OSC_OUT",4:"GND"},"load 9 pF")
c("C23","10p C0G","OSC_IN"); c("C24","10p C0G","OSC_OUT")
r("R13","10k","BOOT0","GND")
r("R14","1k","LED_OK","LED_A"); a("D3","Device","LED","green","LED_SMD:LED_0603_1608Metric",{1:"GND",2:"LED_A"},"for tests; keep it off while the camera works")
a("J3","Connector_Generic","Conn_01x05","Debug","Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",{1:"+3V3",2:"SWDIO",3:"SWCLK",4:"NRST",5:"GND"},"holes only, no header fitted")
# 5 CAN
a("U5","Interface_CAN_LIN","TCAN334","TCAN334GDR","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",{1:"CAN_TX",2:"GND",3:"+3V3",4:"CAN_RX",5:"GND",6:"CANL",7:"CANH",8:"GND"})
c("C25","100n","+3V3"); a("D2","Power_Protection","NUP2105L","NUP2105L","Package_TO_SOT_SMD:SOT-23",{1:"CANH",2:"CANL",3:"GND"})
a("R15","Device","R","120R","Resistor_SMD:R_0805_2012Metric",{1:"CANH",2:"CAN_TERM"}); a("JP1","Jumper","SolderJumper_2_Open","CAN end","Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",{1:"CAN_TERM",2:"CANL"},"close when this is the last module")
# 6 distance and motion sensors
a("U6","module_s","VL53L5CX","VL53L5CX","module_s:ST_VL53L5CX",{"A1":"TOF_RST","A2":"GND","A3":"TOF_INT","A4":"+3V3S","A5":"TOF_LPN","A6":"GND","A7":"GND","B1":"+3V3S","B4":"GND","B7":"+3V3S","C1":"GND","C2":"TOF_GPIO","C3":"SDA","C4":"SCL","C5":NC,"C6":"GND","C7":"GND"},"distance sensor, 8 x 8 zones")
c("C26","4.7u","+3V3S",fp=C06); c("C27","100n","+3V3S")
r("R16","2.2k","+3V3S","SCL"); r("R17","2.2k","+3V3S","SDA"); r("R18","47k","+3V3S","TOF_INT"); r("R19","47k","+3V3S","TOF_LPN"); r("R20","47k","+3V3S","TOF_GPIO"); r("R21","47k","TOF_RST","GND")
a("U7","module_s","LSM6DSO","LSM6DSOTR","Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",{1:"IMU_MISO",2:"GND",3:"GND",4:"IMU_INT",5:"+3V3",6:"GND",7:"GND",8:"+3V3",9:NC,10:NC,11:NC,12:"IMU_CS",13:"IMU_SCK",14:"IMU_MOSI"},"motion sensor, 6 axes")
c("C28","100n","+3V3"); c("C29","100n","+3V3")
# 7 camera
a("J2","Connector_Generic_MountingPin","Conn_01x24_MountingPin","OV2640 camera","Connector_FFC-FPC:Amphenol_F32R-1A7x1-11024_1x24-1MP_P0.5mm_Horizontal",
  {1:NC,2:"GND",3:"SDA",4:"+2V8",5:"SCL",6:"CAM_RST",7:"CAM_VSYNC",8:"CAM_PWDN",9:"CAM_HREF",10:"+1V2",11:"+2V8",12:"CAM_D7",13:"CAM_XCLK",14:"CAM_D6",15:"GND",16:"CAM_D5",17:"CAM_PCLK",18:"CAM_D4",19:"CAM_D0",20:"CAM_D3",21:"CAM_D1",22:"CAM_D2",23:NC,24:NC,"MP":"GND"},
  "CHECK ON THE REAL CAMERA: which end is pin 1, and contact side (F32R = contacts below, F32Q = contacts above, same pads)")
a("U8","Regulator_Linear","TLV75528PDBV","TLV75528PDBV",S5,{1:"+3V3S",2:"GND",3:"+3V3S",4:NC,5:"+2V8"},"camera 2.8 V")
a("U9","Regulator_Linear","TLV75512PDBV","TLV75512PDBV",S5,{1:"+3V3S",2:"GND",3:"+3V3S",4:NC,5:"+1V2"},"camera 1.2 V")
c("C30","1u","+3V3S"); c("C31","1u","+2V8"); c("C32","100n","+2V8"); c("C33","1u","+1V2"); c("C34","100n","+1V2")
r("R22","10k","+2V8","CAM_RST"); r("R23","10k","CAM_PWDN","GND"); r("R24","33R","XCLK_MCU","CAM_XCLK")
for i in range(4): a(f"H{i+1}","Mechanical","MountingHole","M2","MountingHole:MountingHole_2.2mm_M2",{})
