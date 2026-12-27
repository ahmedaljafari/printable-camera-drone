/* Start-up code, millisecond clock and main loop, the same for both controllers. */
#include "chip.h"
extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
static volatile uint32_t ms;
void Reset_Handler(void);
static void tick(void) { ms++; }
static void trouble(void) { board_safe(); for (;;) {} }     /* the watchdog restarts the board */
__attribute__((section(".vectors"), used)) static void (*const VECTORS[16])(void) = {
    (void (*)(void))&_estack, Reset_Handler, trouble, trouble, trouble, trouble, trouble, trouble, 0, 0, 0, trouble, trouble, 0, trouble, tick};
void Reset_Handler(void) {
    uint32_t *s = &_sidata, *d = &_sdata, last = 0;
    wr(0xE000ED88u, rd(0xE000ED88u) | 0xFu << 20);          /* floating point unit on */
    __asm volatile("dsb\n isb");
    while (d < &_edata) *d++ = *s++;
    for (d = &_sbss; d < &_ebss; d++) *d = 0;
    wr(0xE000ED08u, (uint32_t)(uintptr_t)VECTORS);
    watchdog_init();
    if (!board_init()) trouble();
    wr(0xE000E014u, 15999u); wr(0xE000E018u, 0); wr(0xE000E010u, 7u);   /* 1 ms at 16 MHz */
    for (;;) {
        while (ms == last) __asm volatile("wfi");
        last = ms; board_step(last); watchdog_feed();
    }
}
