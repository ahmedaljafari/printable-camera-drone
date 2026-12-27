/* Program of module S: reports itself, waits for the sensor supply, then looks for the sensors and sends the motion values.
   Not in here yet: taking pictures and measuring distance. Both need the makers' start-up data and a real board. */
#include "chip.h"
#include <string.h>
static struct {
    rm_node n; rm_node_in in; rm_node_out out; rm_info me;
    uint32_t t_accept, t_sensor; uint8_t accepted, imu, on, found;
} N;
enum { F_MOTION = 1, F_CAMERA = 2, F_DISTANCE = 4, F_SUPPLY = 8 };
static const int LATE[] = {S_TOF_RST, S_TOF_INT, S_TOF_LPN, S_CAM_RST, S_CAM_PWDN, S_CAM_HREF, S_CAM_PCLK, S_CAM_VSYNC, S_CAM_XCLK, S_I2C_SCL, S_I2C_SDA};

/* ---------------- motion sensor, SPI by hand (mode 3). It has the controller's own supply. ---------------- */
static uint8_t spi(uint8_t v) {
    int i; uint8_t r = 0;
    for (i = 7; i >= 0; i--) {
        pin_set(S_IMU_SCK, 0); pin_set(S_IMU_MOSI, v >> i & 1); wait_us(1);
        pin_set(S_IMU_SCK, 1); r = (uint8_t)(r << 1 | pin_get(S_IMU_MISO)); wait_us(1);
    }
    return r;
}
static void imu_write(uint8_t reg, uint8_t v) { pin_set(S_IMU_CS, 0); spi(reg); spi(v); pin_set(S_IMU_CS, 1); }
static void imu_read(uint8_t reg, uint8_t *d, int n) { pin_set(S_IMU_CS, 0); spi(reg | 0x80); while (n--) *d++ = spi(0); pin_set(S_IMU_CS, 1); }
static int imu_init(void) {
    uint8_t id;
    imu_read(0x0F, &id, 1); if (id != 0x6C) return 0;
    imu_write(0x12, 0x44);                                  /* whole values only, count the address up */
    imu_write(0x10, 0x4C);                                  /* 104 per second, 8 g */
    imu_write(0x11, 0x48);                                  /* 104 per second, 1000 degrees per second */
    return 1;
}

/* ---------------- slow two-wire bus of camera and distance sensor ---------------- */
static void scl(int v) { pin_set(S_I2C_SCL, v); wait_us(5); }
static void sda(int v) { pin_set(S_I2C_SDA, v); wait_us(5); }
static void i2c_start(void) { sda(1); scl(1); sda(0); scl(0); }
static void i2c_stop(void) { sda(0); scl(1); sda(1); }
static int i2c_tx(uint8_t v) { int i, ack; for (i = 7; i >= 0; i--) { sda(v >> i & 1); scl(1); scl(0); } sda(1); scl(1); ack = !pin_get(S_I2C_SDA); scl(0); return ack; }
static uint8_t i2c_rx(void) { int i; uint8_t r = 0; sda(1); for (i = 0; i < 8; i++) { scl(1); r = (uint8_t)(r << 1 | pin_get(S_I2C_SDA)); scl(0); } sda(1); scl(1); scl(0); return r; }   /* one byte, no more wanted */
static int i2c_write(uint8_t adr, const uint8_t *d, int n) { int ok; i2c_start(); ok = i2c_tx((uint8_t)(adr << 1)); while (ok && n--) ok = i2c_tx(*d++); i2c_stop(); return ok; }
static int i2c_read(uint8_t adr) { int r = -1; i2c_start(); if (i2c_tx((uint8_t)(adr << 1 | 1))) r = i2c_rx(); i2c_stop(); return r; }

static void sensors_on(void) {
    static const uint8_t BANK[] = {0xFF, 0x01}, PID = 0x0A, PAGE[] = {0x7F, 0xFF, 0x00}, BACK[] = {0x7F, 0xFF, 0x02}, ID[] = {0x00, 0x00};
    pin_set(S_I2C_SCL, 1); pin_set(S_I2C_SDA, 1);
    pin_open_drain(S_I2C_SCL); pin_open_drain(S_I2C_SDA);
    pin_mode(S_I2C_SCL, PIN_OUT); pin_mode(S_I2C_SDA, PIN_OUT);
    pin_af(S_CAM_XCLK, 0); wait_us(1000);                   /* the camera answers only with a clock */
    if (i2c_write(0x30, BANK, 2) && i2c_write(0x30, &PID, 1) && i2c_read(0x30) == 0x26) N.found |= F_CAMERA;
    pin_mode(S_CAM_XCLK, PIN_ANALOG);
    pin_set(S_CAM_PWDN, 1); pin_mode(S_CAM_PWDN, PIN_OUT);  /* asleep until the picture part exists: less heat */
    if (i2c_write(0x29, PAGE, 3) && i2c_write(0x29, ID, 2) && i2c_read(0x29) == 0xF0) N.found |= F_DISTANCE;
    i2c_write(0x29, BACK, 3);
    N.on = 1;
}
static void sensors_off(void) { unsigned i; for (i = 0; i < sizeof LATE / sizeof *LATE; i++) pin_mode(LATE[i], PIN_ANALOG); N.found = 0; N.on = 0; }

void board_safe(void) { sensors_off(); }
int board_init(void) {
    static const int D[] = S_CAM_D; unsigned i;
    memset(&N, 0, sizeof N);
    if (!clock_init()) return 0;
    sensors_off(); for (i = 0; i < 8; i++) pin_mode(D[i], PIN_ANALOG);
    pin_mode(S_EN, PIN_IN); pin_mode(S_SENS_OK, PIN_IN); pin_mode(S_IMU_MISO, PIN_IN); pin_mode(S_IMU_INT, PIN_IN);
    pin_set(S_IMU_CS, 1); pin_set(S_IMU_SCK, 1); pin_set(S_LED_OK, 0);
    pin_mode(S_IMU_CS, PIN_OUT); pin_mode(S_IMU_SCK, PIN_OUT); pin_mode(S_IMU_MOSI, PIN_OUT); pin_mode(S_LED_OK, PIN_OUT);
    put(0x44020C1Cu, 15u << 18 | 7u << 22, 1u << 18 | 2u << 22);   /* camera clock = crystal, 16 MHz; the pin stays off */
    can_init();
    rm_node_init(&N.n);
    N.me.serial = chip_serial(); N.me.type = RM_TYPE_SENSOR; N.me.version = RM_VERSION;
    N.me.max_ma = 150; N.me.vmin_dv = 150; N.me.vmax_dv = 260;
    return 1;
}
static void put16(uint8_t *d, int32_t v) { v = v > 32767 ? 32767 : v < -32768 ? -32768 : v; d[0] = (uint8_t)v; d[1] = (uint8_t)(v >> 8); }
static void send_motion(uint32_t t) {
    rm_frame f; uint8_t r[14]; int i;
    memset(&f, 0, sizeof f); f.id = RM_ID_SENSOR; f.len = 16;
    if (!N.imu) N.imu = (uint8_t)imu_init();
    f.data[0] = (uint8_t)(N.found | (N.on ? F_SUPPLY : 0) | (N.imu ? F_MOTION : 0));
    put16(f.data + 2, (int16_t)(uint16_t)t);
    if (N.imu) {
        imu_read(0x20, r, 14);                              /* temperature, turning rate, acceleration */
        for (i = 0; i < 14 && r[i] == r[0]; i++) {}
        if (i == 14) { N.imu = 0; f.data[0] &= (uint8_t)~F_MOTION; }   /* all the same: nothing is answering */
        else {
            f.data[1] = (uint8_t)(25 + (int16_t)(r[0] | r[1] << 8) / 256);
            for (i = 0; i < 3; i++) put16(f.data + 10 + 2 * i, (int16_t)(r[2 + 2 * i] | r[3 + 2 * i] << 8) * 35 / 100);     /* 0.1 degree per second */
            for (i = 0; i < 3; i++) put16(f.data + 4 + 2 * i, (int16_t)(r[8 + 2 * i] | r[9 + 2 * i] << 8) * 244 / 1000);    /* 0.001 g */
        }
    }
    can_send(&f);
}
void board_step(uint32_t t) {
    rm_frame f;
    while (can_get(&f)) if (f.id == RM_ID_ACCEPT && f.len >= 4) {
        uint32_t s = f.data[0] | (uint32_t)f.data[1] << 8 | (uint32_t)f.data[2] << 16 | (uint32_t)f.data[3] << 24;
        if (s == N.me.serial) { N.accepted = 1; N.t_accept = t; }
    }
    can_care();
    if (t - N.t_accept > 200u) N.accepted = 0;
    N.in.t_ms = t; N.in.enable = (uint8_t)pin_get(S_EN); N.in.sens_ok = (uint8_t)pin_get(S_SENS_OK); N.in.accepted = N.accepted;
    rm_node_step(&N.n, &N.in, &N.out);
    if (!N.out.sensor_pins_on && N.on) sensors_off();
    if (N.out.sensor_pins_on && !N.on) sensors_on();
    if (N.out.send_hello) { rm_hello_pack(&N.me, &f); can_send(&f); }
    if (N.out.send_heartbeat) { memset(&f, 0, sizeof f); f.id = RM_ID_HEARTBEAT; f.len = 1; f.data[0] = N.n.state; can_send(&f); }
    if (N.n.state == RM_S_RUN && t - N.t_sensor >= 20u) { N.t_sensor = t; send_motion(t); }
    pin_set(S_LED_OK, N.in.enable && N.n.state != RM_S_RUN && (t >> 8 & 1u));   /* dark while the camera works */
}
#ifdef HOST_TEST
int test_state(void) { return N.n.state; }
int test_error(void) { return N.found; }
#endif
