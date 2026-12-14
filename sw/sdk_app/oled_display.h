#ifndef OLED_DISPLAY_H
#define OLED_DISPLAY_H

#include <stdint.h>

#ifndef OLED_BASE_ADDR
#define OLED_BASE_ADDR  0x43C10000U
#endif

void oled_init(void);
void oled_write_line(uint8_t row, const char *text);
void oled_refresh(void);
void oled_show_inference_result(
    const char *ship_class,
    double conv_ms,
    double total_ms,
    double speedup
);

#endif // OLED_DISPLAY_H
