#include "oled_display.h"
#include <stdio.h>
#include <string.h>

#ifdef __arm__
#include "xil_io.h"
#define OLED_REG_CHAR_OFFSET(idx)  (0x00U + ((uint32_t)(idx) << 2))
#define OLED_REG_CTRL              0x100U
#else
static uint8_t host_oled_buf[4][17];
#endif

void oled_init(void) {
#ifdef __arm__
    Xil_Out32(OLED_BASE_ADDR + OLED_REG_CTRL, 0x01U);
#else
    memset(host_oled_buf, ' ', sizeof(host_oled_buf));
    for (int r = 0; r < 4; r++) {
        host_oled_buf[r][16] = '\0';
    }
#endif
}

void oled_write_line(uint8_t row, const char *text) {
    if (row >= 4 || text == NULL) {
        return;
    }
    char padded[17];
    memset(padded, ' ', 16);
    padded[16] = '\0';
    size_t len = strlen(text);
    if (len > 16) len = 16;
    memcpy(padded, text, len);

#ifdef __arm__
    for (uint8_t col = 0; col < 16; col++) {
        uint8_t addr = (uint8_t)((row << 4) | col);
        Xil_Out32(OLED_BASE_ADDR + OLED_REG_CHAR_OFFSET(addr), (uint32_t)(uint8_t)padded[col]);
    }
#else
    memcpy(host_oled_buf[row], padded, 17);
#endif
}

void oled_refresh(void) {
#ifdef __arm__
    Xil_Out32(OLED_BASE_ADDR + OLED_REG_CTRL, 0x02U);
#else
    printf("+------------------+\n");
    for (int r = 0; r < 4; r++) {
        printf("| %s |\n", host_oled_buf[r]);
    }
    printf("+------------------+\n");
#endif
}

void oled_show_inference_result(
    const char *ship_class,
    double conv_ms,
    double total_ms,
    double speedup
) {
    char line0[17], line1[17], line2[17], line3[17];
    snprintf(line0, sizeof(line0), "TARGET: %-8.8s", ship_class ? ship_class : "UNKNOWN");
    snprintf(line1, sizeof(line1), "CONV: %5.0f ms  ", conv_ms);
    snprintf(line2, sizeof(line2), "TOTAL:%5.0f ms  ", total_ms);
    snprintf(line3, sizeof(line3), "SPEEDUP:%4.1fX   ", speedup);

    oled_write_line(0, line0);
    oled_write_line(1, line1);
    oled_write_line(2, line2);
    oled_write_line(3, line3);
    oled_refresh();
}
