#include "chip.h"
#include <string.h>
#ifdef HOST_TEST
uint32_t (*sim_rd)(uint32_t); void (*sim_wr)(uint32_t, uint32_t);
#endif
#if defined MODULE_P
#define RCC 0x40021000u
#define CFGR (RCC + 0x08u)
#define SWS_SHIFT 2
#define GPIO 0x48000000u
#define CAN 0x40006400u
#define CANRAM 0x4000A400u
#define UID 0x1FFF7590u
#elif defined MODULE_S
#define RCC 0x44020C00u
#define CFGR (RCC + 0x1Cu)
#define SWS_SHIFT 3
#define GPIO 0x42020000u
#define CAN 0x4000A400u
#define CANRAM 0x4000AC00u
#define UID 0x08FFF800u
#else
#error "define MODULE_P or MODULE_S"
#endif
#define IWDG 0x40003000u
#define PORT(p) (GPIO + 0x400u * (uint32_t)((p) >> 4))
#define BIT(p) ((uint32_t)(p) & 15u)

/* ---------------- pins ---------------- */
void pin_mode(int p, int m) { put(PORT(p), 3u << 2 * BIT(p), (uint32_t)m << 2 * BIT(p)); }
void pin_af(int p, int af) { put(PORT(p) + 0x20u + (BIT(p) >> 3) * 4, 15u << 4 * (BIT(p) & 7u), (uint32_t)af << 4 * (BIT(p) & 7u)); pin_mode(p, PIN_AF); }
void pin_open_drain(int p) { set(PORT(p) + 0x04u, 1u << BIT(p)); }
void pin_set(int p, int on) { wr(PORT(p) + 0x18u, 1u << (BIT(p) + (on ? 0u : 16u))); }
int  pin_get(int p) { return (int)(rd(PORT(p) + 0x10u) >> BIT(p) & 1u); }

/* ---------------- clock and watchdog ---------------- */
static int until(uint32_t a, uint32_t m, uint32_t v) {      /* never waits forever */
    uint32_t n = 200000u; while (n--) if ((rd(a) & m) == v) return 1;
    return 0;
}
int clock_init(void) {
    set(RCC, 1u << 16);                                     /* crystal on */
    if (!until(RCC, 1u << 17, 1u << 17)) return 0;
    put(CFGR, 3u, 2u);                                      /* run from the crystal */
    if (!until(CFGR, 3u << SWS_SHIFT, 2u << SWS_SHIFT)) return 0;
#if defined MODULE_P
    set(RCC + 0x4Cu, 1u << 0 | 1u << 1 | 1u << 13);         /* ports A, B and the ADC */
    put(RCC + 0x88u, 3u << 24, 0);                          /* CAN clock = crystal */
    set(RCC + 0x58u, 1u << 25);
    (void)rd(RCC + 0x58u);
#else
    set(RCC + 0x8Cu, 7u);                                   /* ports A, B, C */
    put(RCC + 0xE8u, 3u << 8, 0);
    set(RCC + 0xA0u, 1u << 9);
    (void)rd(RCC + 0xA0u);
#endif
    return 1;
}
void watchdog_init(void) {                                  /* 32 kHz / 8 = 4 kHz, 400 counts = 100 ms */
    wr(IWDG, 0xCCCCu); wr(IWDG, 0x5555u); wr(IWDG + 4, 1u); wr(IWDG + 8, 400u);
    until(IWDG + 12, 7u, 0); wr(IWDG, 0xAAAAu);
}
void watchdog_feed(void) { wr(IWDG, 0xAAAAu); }
uint32_t chip_serial(void) { return rd(UID) ^ rd(UID + 4) ^ rd(UID + 8); }

/* ---------------- CAN FD, 1 Mbit/s in both parts of a frame ---------------- */
#define RXF (CANRAM + 0xB0u)
#define TXB (CANRAM + 0x278u)
static const uint8_t LEN[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64};
void can_init(void) {
    uint32_t i;
    pin_af(RM_PIN('A', 11), 9); pin_af(RM_PIN('A', 12), 9);
    set(CAN + 0x18u, 1u); until(CAN + 0x18u, 1u, 1u);       /* configuration mode */
    set(CAN + 0x18u, 2u);
    set(CAN + 0x18u, 1u << 8);                              /* CAN FD, no faster data part */
    for (i = 0; i < 0x350u; i += 4) wr(CANRAM + i, 0);
    wr(CAN + 0x1Cu, 2u << 25 | 11u << 8 | 2u);              /* 16 steps per bit, sampled at 81 % */
    wr(CAN + 0x0Cu, 11u << 8 | 2u << 4 | 2u);
    wr(CAN + 0x80u, 2u << 2 | 3u);                          /* standard frames into FIFO 0; refuse long numbers and remote requests */
    put(CAN + 0x18u, 1u, 0); until(CAN + 0x18u, 1u, 0);
}
int can_send(const rm_frame *f) {
    uint32_t s = rd(CAN + 0xC4u), i, k, w, dlc = 0, a;
    if (s >> 21 & 1u || f->len > 64 || f->id > 0x7FFu) return 0;
    i = s >> 16 & 3u; a = TXB + 72u * i;
    while (LEN[dlc] < f->len) dlc++;
    wr(a, f->id << 18); wr(a + 4, dlc << 16 | 1u << 21);
    for (k = 0; k < LEN[dlc]; k += 4) {
        uint32_t j; w = 0;
        for (j = 0; j < 4 && k + j < f->len; j++) w |= (uint32_t)f->data[k + j] << 8 * j;
        wr(a + 8 + k, w);
    }
    wr(CAN + 0xCCu, 1u << i);
    return 1;
}
int can_get(rm_frame *f) {
    uint32_t s = rd(CAN + 0x90u), i, k, a, w = 0;
    if (!(s & 15u)) return 0;
    i = s >> 8 & 3u; a = RXF + 72u * i;
    memset(f, 0, sizeof *f);
    f->id = rd(a) >> 18 & 0x7FFu; f->len = LEN[rd(a + 4) >> 16 & 15u];
    for (k = 0; k < f->len; k++) { if (!(k & 3u)) w = rd(a + 8 + k); f->data[k] = (uint8_t)(w >> 8 * (k & 3u)); }
    wr(CAN + 0x94u, i);                                     /* give the place back */
    return 1;
}
void can_cancel(void) { wr(CAN + 0xD0u, 7u); }
void can_care(void) { if (rd(CAN + 0x44u) >> 7 & 1u) put(CAN + 0x18u, 1u, 0); }

/* ---------------- analog inputs, module P only ---------------- */
#if defined MODULE_P
#define ADC1 0x50000000u
static int adc_one(uint32_t a) {
    wr(a + 8, 0);                                           /* leave deep sleep */
    wr(a + 8, 1u << 28); wait_us(30);                       /* its own regulator */
    wr(a + 8, 1u << 28 | 1u << 31);                         /* self calibration */
    if (!until(a + 8, 1u << 31, 0)) return 0;
    wait_us(5);
    wr(a, 1u); wr(a + 8, 1u << 28 | 1u);
    if (!until(a, 1u, 1u)) return 0;
    wr(a + 0x0C, 1u << 12);
    wr(a + 0x14, 5u << 3 | 5u << 6 | 5u << 9 | 5u << 12);   /* channels 1..4: 92.5 clocks */
    wr(a + 0x18, 5u << 21);                                 /* channel 17 */
    return 1;
}
int adc_init(void) {
    put(ADC1 + 0x308u, 3u << 16, 2u << 16);                 /* 8 MHz */
    return adc_one(ADC1) && adc_one(ADC1 + 0x100u);
}
int adc_read(int ch, int second) {
    uint32_t a = ADC1 + (second ? 0x100u : 0u), n = 300u;
    wr(a + 0x30, (uint32_t)ch << 6); wr(a, 4u);
    wr(a + 8, 1u << 28 | 1u << 2);
    while (n--) if (rd(a) & 4u) return (int)(rd(a + 0x40) & 0xFFFu);
    return -1;
}
#endif
