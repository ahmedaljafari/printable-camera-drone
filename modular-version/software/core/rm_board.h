/* Pin list of the two boards, taken from the finished KiCad boards (draft 0.1). Used by the programs in ../firmware. */
#ifndef RM_BOARD_H
#define RM_BOARD_H
#define RM_PIN(port, n) (((port) - 'A') * 16 + (n))
/* module P: STM32G431KB, 16 MHz crystal */
#define P_IMON     RM_PIN('A', 0)   /* analog in: current */
#define P_VBAT     RM_PIN('A', 1)   /* analog in */
#define P_VOUT     RM_PIN('A', 2)   /* analog in */
#define P_ID       RM_PIN('A', 3)   /* analog in: which module is below */
#define P_TEMP     RM_PIN('A', 4)   /* analog in */
#define P_PWR_EN   RM_PIN('A', 6)   /* out: V+ */
#define P_PWR_FLT  RM_PIN('A', 7)
#define P_PWR_PG   RM_PIN('B', 0)
#define P_V5_EN    RM_PIN('A', 8)
#define P_V5_FLT   RM_PIN('A', 9)
#define P_EN_NEXT  RM_PIN('A', 10)
#define P_CAN_RX   RM_PIN('A', 11)
#define P_CAN_TX   RM_PIN('A', 12)
#define P_LED_OK   RM_PIN('A', 15)
#define P_LED_PWR  RM_PIN('B', 3)
/* module S: STM32H563RI */
#define S_EN       RM_PIN('A', 1)
#define S_SENS_OK  RM_PIN('A', 2)   /* sensor pins stay inputs while this is low */
#define S_TOF_RST  RM_PIN('A', 0)
#define S_TOF_INT  RM_PIN('C', 0)
#define S_TOF_LPN  RM_PIN('C', 1)
#define S_CAM_RST  RM_PIN('C', 2)
#define S_CAM_PWDN RM_PIN('C', 3)
#define S_CAM_HREF RM_PIN('A', 4)
#define S_CAM_PCLK RM_PIN('A', 6)
#define S_CAM_VSYNC RM_PIN('B', 7)
#define S_CAM_XCLK RM_PIN('A', 8)
#define S_CAM_D    { RM_PIN('C', 6), RM_PIN('C', 7), RM_PIN('C', 8), RM_PIN('C', 9), RM_PIN('C', 11), RM_PIN('B', 6), RM_PIN('B', 8), RM_PIN('B', 4) }
#define S_LED_OK   RM_PIN('C', 4)
#define S_IMU_INT  RM_PIN('B', 0)
#define S_IMU_CS   RM_PIN('B', 1)
#define S_IMU_SCK  RM_PIN('B', 13)
#define S_IMU_MISO RM_PIN('B', 14)
#define S_IMU_MOSI RM_PIN('B', 15)
#define S_I2C_SCL  RM_PIN('B', 10)
#define S_I2C_SDA  RM_PIN('B', 12)
#define S_CAN_RX   RM_PIN('A', 11)
#define S_CAN_TX   RM_PIN('A', 12)
#endif
