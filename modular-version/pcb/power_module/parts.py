"""One list for the whole board: reference, symbol, value, footprint, nets, place on the sheet, place on the board."""
R4,C4="Resistor_SMD:R_0402_1005Metric","Capacitor_SMD:C_0402_1005Metric"
C12,C06="Capacitor_SMD:C_1206_3216Metric","Capacitor_SMD:C_0603_1608Metric"
P=[]   # ref, lib, symbol, value, footprint, {pin: net}, (sheet x, y), note
def a(ref,lib,sym,val,fp,nets,xy,note=""): P.append((ref,lib,sym,val,fp,nets,xy,note))
def r(ref,val,n1,n2,xy,note=""): a(ref,"Device","R",val,R4,{1:n1,2:n2},xy,note)
def c(ref,val,n1,xy,n2="GND",fp=C4,note=""): a(ref,"Device","C",val,fp,{1:n1,2:n2},xy,note)
NC=None
# 1 battery input and protection
a("J1","Connector_Generic","Conn_01x04","From host: V+ V+ GND GND","module_p:WirePads_1x04_P3.4mm",{1:"VIN_RAW",2:"VIN_RAW",3:"GND",4:"GND"},(40,60),"20 AWG wires to the lid pads")
a("F1","Device","Fuse","7A","Fuse:Fuse_Littelfuse-NANO2-451_453",{1:"VIN_RAW",2:"VIN_FUSED"},(62,60),"Littelfuse 0451007")
a("Q1","module_p","AO4485","AO4485","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",{1:"VBAT",2:"VBAT",3:"VBAT",4:"Q1_G",5:"VIN_FUSED",6:"VIN_FUSED",7:"VIN_FUSED",8:"VIN_FUSED"},(92,60),"reverse battery protection")
a("D1","Device","D_Zener","12V","Diode_SMD:D_SOD-123",{1:"VBAT",2:"Q1_G"},(92,84),"BZT52C12")
r("R1","100k","Q1_G","GND",(120,84))
a("D2","Device","D_Zener","SMBJ28A","Diode_SMD:D_SMB",{1:"VBAT",2:"GND"},(92,98),"surge clamp, one-directional")
c("C1","100n 50V","VBAT",(140,84))
# 2 main switch
a("U1","Power_Management","TPS26631PWP","TPS26631PWP","Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias",
  {1:"VBAT",2:"VBAT",3:"VBAT",4:NC,5:NC,6:"VBAT",7:"GND",8:"GND",9:"GND",10:"SW_DVDT",11:"SW_ILIM",12:NC,13:"PWR_EN",14:"SW_IMON",15:"PWR_FLT",16:"SW_PGTH",17:"PWR_PG",18:"VOUT",19:"VOUT",20:"VOUT",21:"GND"},(195,72),"electronic fuse, off until the module is accepted, latches off after a fault")
c("C4","1u 50V","VBAT",(160,84),fp="Capacitor_SMD:C_0805_2012Metric")
c("C5","100n","SW_DVDT",(160,116),note="soft start about 50 ms")
r("R2","3.65k","SW_ILIM","GND",(175,116),"limit 4.9 A")
r("R3","33k","PWR_EN","GND",(190,116),"keeps the switch off during reset")
r("R4","8.06k","SW_IMON","GND",(205,116))
r("R5","1k","SW_IMON","IMON_ADC",(220,116)); c("C6","10n","IMON_ADC",(238,116))
r("R6","10k","+3V3","PWR_FLT",(255,116)); r("R7","10k","+3V3","PWR_PG",(272,116))
r("R8","560k","VOUT","SW_PGTH",(290,72)); r("R9","43k","SW_PGTH","GND",(290,92))
c("C7","10u 50V","VOUT",(252,72),fp=C12); c("C8","100n 50V","VOUT",(270,72))
a("D3","Device","D_Schottky","SS36","Diode_SMD:D_SMA",{1:"VOUT",2:"GND"},(262,94),"clamps the negative kick at switch-off")
r("R10","100k","VBAT","VBAT_ADC",(310,72)); r("R11","10k","VBAT_ADC","GND",(310,92)); c("C9","10n","VBAT_ADC",(326,92))
r("R12","100k","VOUT","VOUT_ADC",(345,72)); r("R13","10k","VOUT_ADC","GND",(345,92)); c("C10","10n","VOUT_ADC",(362,92))
# 3 supplies
a("U2","Regulator_Switching","LM5164DDA","LM5164DDA","Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias",{1:"GND",2:"VBAT",3:"BUCK_EN",4:"BUCK_RON",5:"BUCK_FB",6:NC,7:"BUCK_BST",8:"BUCK_SW",9:"GND"},(70,160),"5 V, 1 A, 300 kHz")
c("C2","4.7u 50V","VBAT",(28,155),fp=C12); c("C3","4.7u 50V","VBAT",(28,175),fp=C12)
r("R14","909k","VBAT","BUCK_EN",(44,190)); r("R15","100k","BUCK_EN","GND",(44,208)); r("R16","41.2k","BUCK_RON","GND",(62,190))
c("C11","2.2n 50V","BUCK_BST",(98,150),"BUCK_SW")
a("L1","Device","L","33uH","Inductor_SMD:L_Bourns_SRN6045TA",{1:"BUCK_SW",2:"+5V"},(116,150),"SRN6045TA-330M")
r("R17","316k","+5V","BUCK_FB",(80,190)); r("R18","100k","BUCK_FB","GND",(80,208))
r("R19","191k","BUCK_SW","BUCK_RIP",(98,190)); c("C12","3.3n","BUCK_RIP",(98,208),"+5V"); c("C13","100p C0G","BUCK_RIP",(116,208),"BUCK_FB")
c("C14","22u 16V","+5V",(134,150),fp=C12); c("C15","22u 16V","+5V",(134,170),fp=C12)
a("U3","Regulator_Linear","TLV75533PDBV","TLV75533PDBV","Package_TO_SOT_SMD:SOT-23-5",{1:"+5V",2:"GND",3:"+5V",4:NC,5:"+3V3"},(165,155))
c("C16","1u","+5V",(150,190)); c("C17","1u","+3V3",(166,190))
a("U4","module_p","TPS2553DBV","TPS2553DBV","Package_TO_SOT_SMD:SOT-23-6",{1:"+5V",2:"GND",3:"V5_EN",4:"V5_FLT",5:"V5_ILIM",6:"5V_OUT"},(150,222),"5 V for recognition, 110 to 150 mA limit")
r("R20","100k","V5_EN","GND",(110,240)); r("R21","210k","V5_ILIM","GND",(186,240)); r("R22","10k","+3V3","V5_FLT",(128,240))
c("C18","100n","+5V",(170,240)); c("C19","1u","5V_OUT",(202,240))
# 4 controller
m={1:"+3V3",17:"+3V3",15:"+3V3",14:"GND",16:"GND",32:"GND",2:"OSC_IN",3:"OSC_OUT",4:"NRST",5:"IMON_ADC",6:"VBAT_ADC",7:"VOUT_ADC",8:"ID_ADC",9:"TEMP_ADC",11:"PWR_EN",12:"PWR_FLT",13:"PWR_PG",18:"V5_EN",19:"V5_FLT",20:"EN_MCU",21:"CAN_RX",22:"CAN_TX",23:"SWDIO",24:"SWCLK",25:"LED_OK",26:"LED_PWR",31:"BOOT0"}
a("U5","MCU_ST_STM32G4","STM32G431KBTx","STM32G431KBT6","Package_QFP:LQFP-32_7x7mm_P0.8mm",{**{i:NC for i in (10,27,28,29,30)},**m},(255,180))
for i,(n,v,net) in enumerate([("C20","100n","+3V3"),("C21","100n","+3V3"),("C22","100n","+3V3"),("C23","1u","+3V3"),("C24","1u","+3V3"),("C27","100n","NRST")]): c(n,v,net,(212+15*i,234))
a("Y1","Device","Crystal_GND24","16MHz","Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",{1:"OSC_IN",2:"GND",3:"OSC_OUT",4:"GND"},(212,195),"load 9 pF")
c("C25","10p C0G","OSC_IN",(200,212)); c("C26","10p C0G","OSC_OUT",(226,212))
r("R23","10k","BOOT0","GND",(302,234))
a("TH1","Device","Thermistor_NTC","10k NTC","Resistor_SMD:R_0603_1608Metric",{1:"TEMP_ADC",2:"GND"},(318,225),"next to the main switch"); r("R29","10k","+3V3","TEMP_ADC",(318,205))
r("R30","1k","LED_OK","LED_OK_A",(302,150)); a("D6","Device","LED","green","LED_SMD:LED_0603_1608Metric",{1:"GND",2:"LED_OK_A"},(326,150))
r("R31","1k","LED_PWR","LED_PWR_A",(302,170)); a("D7","Device","LED","orange","LED_SMD:LED_0603_1608Metric",{1:"GND",2:"LED_PWR_A"},(326,170),"lit when V+ is on")
a("J4","Connector_Generic","Conn_01x05","Debug","Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",{1:"+3V3",2:"SWDIO",3:"SWCLK",4:"NRST",5:"GND"},(345,205))
# 5 CAN and module connector
a("U6","Interface_CAN_LIN","TCAN334","TCAN334GDR","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",{1:"CAN_TX",2:"GND",3:"+3V3",4:"CAN_RX",5:"GND",6:"CANL",7:"CANH",8:"GND"},(378,145))
c("C28","100n","+3V3",(396,170)); a("D4","Power_Protection","NUP2105L","NUP2105L","Package_TO_SOT_SMD:SOT-23",{1:"CANH",2:"CANL",3:"GND"},(372,175))
a("R24","Device","R","120R","Resistor_SMD:R_0805_2012Metric",{1:"CANH",2:"CAN_TERM"},(364,240)); a("JP1","Jumper","SolderJumper_2_Open","CAN end","Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",{1:"CAN_TERM",2:"CANL"},(382,240),"close only at the end of the bus")
a("J3","Connector_Generic_MountingPin","Conn_01x04_MountingPin","CAN to autopilot","Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",{1:NC,2:"CANH",3:"CANL",4:"GND","MP":"GND"},(385,62),"pin 1 (5 V of the autopilot) is left open on purpose")
a("J2","Connector_Generic","Conn_01x10","To next module","module_p:SpringPins_1x10_P3.6mm",{1:"GND",2:"GND",3:"VOUT",4:"VOUT",5:"EN_PIN",6:"5V_OUT",7:"CANH",8:"CANL",9:"ID_PIN",10:"GND"},(385,95),"spring pins, fitted from below")
r("R26","10k","EN_MCU","EN_PIN",(345,160)); a("D5","Diode","BAT54S","BAT54S","Package_TO_SOT_SMD:SOT-23",{1:"GND",2:"+3V3",3:"EN_PIN"},(373,205),"protects the controller if EN touches V+")
r("R27","10k","+3V3","ID_PIN",(394,205)); r("R28","1k","ID_PIN","ID_ADC",(394,225)); c("C29","10n","ID_ADC",(396,247))
for i in range(4): a(f"H{i+1}","Mechanical","MountingHole","M2","MountingHole:MountingHole_2.2mm_M2",{},(230+12*i,248))
FLAGS=[("VBAT",(118,60)),("GND",(134,60)),("+5V",(150,60))]
BOXES=[((20,40),(150,122),"1  Battery input, fuse and reverse protection"),((152,40),(368,122),"2  Main switch: V+ stays off until the module is recognised"),((20,128),(192,262),"3  Supplies: 5 V, 3.3 V and limited 5 V for the next module"),((194,128),(355,262),"4  Controller"),((357,128),(405,262),"5  CAN bus"),((370,40),(405,122),"6  Connectors")]
