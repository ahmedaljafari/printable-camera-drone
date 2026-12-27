/* Small register layer for the two controllers. MODULE_P: STM32G431KB, MODULE_S: STM32H563RI. Both run at 16 MHz from the crystal.
   On a computer (HOST_TEST) every register access goes to a virtual chip, so the same code can be tested. */
#ifndef CHIP_H
#define CHIP_H
#include <stdint.h>
#include "../core/rm_core.h"
#include "../core/rm_board.h"
#ifdef HOST_TEST
extern uint32_t (*sim_rd)(uint32_t); extern void (*sim_wr)(uint32_t, uint32_t);
static inline uint32_t rd(uint32_t a) { return sim_rd(a); }
static inline void wr(uint32_t a, uint32_t v) { sim_wr(a, v); }
static inline void wait_us(uint32_t n) { (void)n; }
#else
static inline uint32_t rd(uint32_t a) { return *(volatile uint32_t *)(uintptr_t)a; }
static inline void wr(uint32_t a, uint32_t v) { *(volatile uint32_t *)(uintptr_t)a = v; }
static inline void wait_us(uint32_t n) { n *= 4; while (n--) __asm volatile("nop"); }   /* at least 4 clocks per turn: waits n us or longer */
#endif
static inline void set(uint32_t a, uint32_t m) { wr(a, rd(a) | m); }
static inline void put(uint32_t a, uint32_t m, uint32_t v) { wr(a, (rd(a) & ~m) | v); }

enum { PIN_IN = 0, PIN_OUT = 1, PIN_AF = 2, PIN_ANALOG = 3 };
void pin_mode(int pin, int mode);
void pin_af(int pin, int af);
void pin_open_drain(int pin);
void pin_set(int pin, int on);
int  pin_get(int pin);

int  clock_init(void);              /* 0: crystal did not start, then nothing may be switched on */
void watchdog_init(void);           /* 100 ms */
void watchdog_feed(void);
void can_init(void);
int  can_send(const rm_frame *f);   /* 0: no free buffer */
int  can_get(rm_frame *f);          /* 0: nothing received */
void can_cancel(void);
void can_care(void);                /* back to work after bus-off */
uint32_t chip_serial(void);
int  adc_init(void);
int  adc_read(int channel, int second_adc);   /* 0..4095, -1: failed */

/* each board supplies these */
int  board_init(void);
void board_step(uint32_t t_ms);
void board_safe(void);              /* all outputs off, used by the error handler */
#endif
