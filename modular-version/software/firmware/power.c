/* Program of module P: reads the board, asks the decision logic, drives the switches. */
#include "chip.h"
#include <math.h>
#include <string.h>
static struct {
    rm_host h; rm_host_in in; rm_host_out out; rm_info me;
    uint32_t t_accept, adc_errors; uint8_t ok;
    rm_frame sensor; uint32_t t_sensor;                     /* last values from module S */
} P;
static const int OUTS[] = {P_PWR_EN, P_V5_EN, P_EN_NEXT, P_LED_OK, P_LED_PWR};

/* Values of the parts on the board, see pcb/power_module/check_values.py */
static uint16_t decivolt(int adc) { return (uint16_t)(adc * 363 / 4095); }                   /* 100 k / 10 k */
static uint16_t milliamp(int adc) { return (uint16_t)(adc * (3300.0f / 4095) / (27.9e-3f * 8.06f)); }   /* 27.9 uA per A into 8.06 k */
/* 10 k NTC to ground, 10 k to 3.3 V. B = 3380 K: the part type is not fixed, and the low value reads warmer above 25 C, never colder. */
static int16_t decidegree(int adc) {
    float r;
    if (adc < 40 || adc > 4055) return 1500;                /* broken or shorted sensor counts as hot */
    r = (float)adc / (4095 - adc);
    return (int16_t)(10.0f * (1.0f / (1.0f / 298.15f + logf(r) / 3380.0f) - 273.15f));
}
void board_safe(void) { pin_set(P_PWR_EN, 0); pin_set(P_V5_EN, 0); pin_set(P_EN_NEXT, 0); }
int board_init(void) {
    static const rm_profile DRONE = {1u << RM_TYPE_SENSOR, 1000};   /* only module S, at most 1 A */
    unsigned i;
    memset(&P, 0, sizeof P);
    if (!clock_init()) return 0;
    for (i = 0; i < sizeof OUTS / sizeof *OUTS; i++) { pin_set(OUTS[i], 0); pin_mode(OUTS[i], PIN_OUT); }
    for (i = 0; i < 5; i++) pin_mode(RM_PIN('A', (int)i), PIN_ANALOG);
    pin_mode(P_PWR_FLT, PIN_IN); pin_mode(P_PWR_PG, PIN_IN); pin_mode(P_V5_FLT, PIN_IN);
    can_init();
    P.ok = (uint8_t)adc_init();
    rm_host_init(&P.h, &DRONE);
    return P.ok;
}
/* steady: working. Slow blink: no module. Otherwise the fault number is counted out in short flashes. */
static int lamp(uint32_t t) {
    if (P.h.state == RM_H_RUN) return P.out.warn ? (t >> 7 & 1u) : 1;
    if (P.h.state != RM_H_FAULT) return t % 2000u < 100u;
    { uint32_t k = t % ((P.h.error + 4u) * 400u); return k / 400u < P.h.error && k % 400u < 200u; }
}
void board_step(uint32_t t) {
    int a[5], i, was_on = P.out.chain_en; rm_frame f;
    for (i = 0; i < 5; i++) a[i] = i < 4 ? adc_read(i + 1, 0) : adc_read(17, 1);
    for (i = 0; i < 5; i++) if (a[i] < 0) P.adc_errors++;
    while (can_get(&f)) {
        rm_host_rx(&P.h, &f, t);
        if (f.id == RM_ID_SENSOR) { P.sensor = f; P.t_sensor = t; }
    }
    can_care();
    P.in.t_ms = t;
    P.in.id_adc = a[3] < 0 ? 4095 : (uint16_t)a[3];         /* cannot read: same as no module, everything goes off */
    P.in.bus_ma = a[0] < 0 ? 65535 : milliamp(a[0]);
    P.in.vbat_dv = a[1] < 0 ? 0 : decivolt(a[1]);
    P.in.temp_dc = a[4] < 0 ? 1500 : decidegree(a[4]);
    P.in.sw_fault = !pin_get(P_PWR_FLT);
    P.in.v5_fault = !pin_get(P_V5_FLT);
    P.in.sw_good = pin_get(P_PWR_PG) && a[2] >= 0 && decivolt(a[2]) + 20 >= P.in.vbat_dv;
    rm_host_step(&P.h, &P.in, &P.out);
    if (!P.out.vplus_en) pin_set(P_PWR_EN, 0);              /* off first, on last */
    pin_set(P_V5_EN, P.out.v5_en); pin_set(P_EN_NEXT, P.out.chain_en);
    if (P.out.vplus_en) pin_set(P_PWR_EN, 1);
    if (was_on && !P.out.chain_en) can_cancel();            /* no old message may reach the next module */
    if (P.out.send_accept && t - P.t_accept >= 20u) {       /* names the module, so no other one feels accepted */
        uint32_t s = P.h.info.serial;
        memset(&f, 0, sizeof f); f.id = RM_ID_ACCEPT; f.len = 4;
        for (i = 0; i < 4; i++) f.data[i] = (uint8_t)(s >> 8 * i);
        if (can_send(&f)) P.t_accept = t;
    }
    pin_set(P_LED_OK, lamp(t)); pin_set(P_LED_PWR, P.out.vplus_en);
}
#ifdef HOST_TEST
int test_state(void) { return P.h.state; }
int test_error(void) { return P.h.error; }
int test_in(int k) { return k == 0 ? P.in.bus_ma : k == 1 ? P.in.vbat_dv : k == 2 ? P.in.temp_dc : (int)P.in.id_adc; }
int test_sensor(uint8_t *d) { memcpy(d, P.sensor.data, 16); return (int)P.t_sensor; }
#endif
