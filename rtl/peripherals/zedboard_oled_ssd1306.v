// ============================================================================
// Module: zedboard_oled_ssd1306.v
// Description: Synthesizable SPI Controller & Text Framebuffer for Avnet
//              ZedBoard 128x32 SSD1306 OLED Display (UG-2832HSWEG04).
//
// Features:
//   - Power-on initialization sequence (VDD -> RES -> Charge Pump -> VBAT)
//   - 4x16 ASCII character buffer writable over simple 32-bit register bus
//   - 1.56 MHz SPI clock derived from 100 MHz PL system clock
// ============================================================================

`timescale 1ns / 1ps

module zedboard_oled_ssd1306 #(
    parameter CLK_DIV = 32  // 100 MHz / (2 * 32) = 1.5625 MHz SPI SCLK
)(
    input  wire        clk,
    input  wire        rst_n,

    // Memory-mapped character buffer write interface (4 rows x 16 chars = 64 bytes)
    input  wire        wr_en,
    input  wire [5:0]  char_addr,   // [5:4] = row (0..3), [3:0] = col (0..15)
    input  wire [7:0]  char_data,
    input  wire        refresh_req,
    output reg         busy,

    // Physical ZedBoard Bank 13 OLED Pins
    output reg         oled_sclk,
    output reg         oled_sdin,
    output reg         oled_dc,
    output reg         oled_res,
    output reg         oled_vbat,
    output reg         oled_vdd
);

    // 64-byte ASCII display RAM (4 rows x 16 characters)
    reg [7:0] char_ram [0:63];
    integer k;

    // 5x7 compact ASCII column lookup helper (subset + fallback glyph)
    function [7:0] font_col;
        input [7:0] ascii;
        input [2:0] col_idx;
        begin
            case (ascii)
                8'h20: font_col = 8'h00; // ' '
                8'h3A: font_col = (col_idx == 2) ? 8'h36 : 8'h00; // ':'
                8'h2E: font_col = (col_idx == 2) ? 8'h60 : 8'h00; // '.'
                8'h30: font_col = (col_idx == 0 || col_idx == 4) ? 8'h3E : 8'h41; // '0'
                8'h31: font_col = (col_idx == 2) ? 8'h7F : 8'h00; // '1'
                8'h32: font_col = (col_idx == 0) ? 8'h42 : (col_idx == 4 ? 8'h46 : 8'h61); // '2'
                8'h33: font_col = (col_idx == 4) ? 8'h36 : 8'h49; // '3'
                8'h36: font_col = (col_idx == 0) ? 8'h3C : 8'h4A; // '6'
                default: font_col = (col_idx == 0 || col_idx == 4) ? 8'h7E : 8'h09;
            endcase
        end
    endfunction

    // SSD1306 Initialization Command ROM (16 essential init bytes)
    reg [7:0] init_cmd [0:15];
    initial begin
        init_cmd[0]  = 8'hAE; // Display OFF
        init_cmd[1]  = 8'hD5; // Set Display Clock Divide
        init_cmd[2]  = 8'h80;
        init_cmd[3]  = 8'hA8; // Set Multiplex Ratio (32 lines)
        init_cmd[4]  = 8'h1F;
        init_cmd[5]  = 8'hD3; // Display Offset
        init_cmd[6]  = 8'h00;
        init_cmd[7]  = 8'h8D; // Charge Pump
        init_cmd[8]  = 8'h14;
        init_cmd[9]  = 8'hDA; // COM Pins Hardware Config
        init_cmd[10] = 8'h02;
        init_cmd[11] = 8'h81; // Contrast
        init_cmd[12] = 8'h8F;
        init_cmd[13] = 8'hA1; // Segment Re-map
        init_cmd[14] = 8'hC8; // COM Output Scan Direction
        init_cmd[15] = 8'hAF; // Display ON
    end

    localparam ST_POWER_VDD  = 3'd0;
    localparam ST_INIT_CMDS  = 3'd1;
    localparam ST_IDLE       = 3'd2;
    localparam ST_SEND_DATA  = 3'd3;
    localparam ST_SPI_SHIFT  = 3'd4;

    reg [2:0]  state;
    reg [2:0]  ret_state;
    reg [15:0] wait_cnt;
    reg [3:0]  cmd_idx;
    reg [5:0]  disp_idx;
    reg [2:0]  glyph_col;
    reg [7:0]  spi_byte;
    reg [3:0]  spi_bit;
    reg [6:0]  clk_cnt;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state     <= ST_POWER_VDD;
            ret_state <= ST_IDLE;
            busy      <= 1'b1;
            oled_sclk <= 1'b1;
            oled_sdin <= 1'b0;
            oled_dc   <= 1'b0;
            oled_res  <= 1'b0;
            oled_vbat <= 1'b1; // Active-low P-FET enable
            oled_vdd  <= 1'b0; // Turn VDD ON (active-low)
            wait_cnt  <= 16'd0;
            cmd_idx   <= 4'd0;
            disp_idx  <= 6'd0;
            glyph_col <= 3'd0;
            clk_cnt   <= 7'd0;
            for (k = 0; k < 64; k = k + 1) begin
                char_ram[k] <= 8'h20;
            end
        end else begin
            if (wr_en) begin
                char_ram[char_addr] <= char_data;
            end

            case (state)
                ST_POWER_VDD: begin
                    busy <= 1'b1;
                    if (wait_cnt < 16'd1000) begin
                        wait_cnt <= wait_cnt + 16'd1;
                        oled_res <= (wait_cnt > 16'd500) ? 1'b1 : 1'b0;
                    end else begin
                        oled_vbat <= 1'b0; // Enable VBAT
                        cmd_idx   <= 4'd0;
                        state     <= ST_INIT_CMDS;
                    end
                end

                ST_INIT_CMDS: begin
                    oled_dc   <= 1'b0; // Command mode
                    spi_byte  <= init_cmd[cmd_idx];
                    spi_bit   <= 4'd8;
                    clk_cnt   <= 7'd0;
                    ret_state <= (cmd_idx == 4'd15) ? ST_IDLE : ST_INIT_CMDS;
                    cmd_idx   <= cmd_idx + 4'd1;
                    state     <= ST_SPI_SHIFT;
                end

                ST_IDLE: begin
                    busy      <= 1'b0;
                    oled_sclk <= 1'b1;
                    if (refresh_req) begin
                        busy      <= 1'b1;
                        disp_idx  <= 6'd0;
                        glyph_col <= 3'd0;
                        state     <= ST_SEND_DATA;
                    end
                end

                ST_SEND_DATA: begin
                    oled_dc  <= 1'b1; // Pixel data mode
                    spi_byte <= (glyph_col < 3'd5) ? font_col(char_ram[disp_idx], glyph_col) : 8'h00;
                    spi_bit  <= 4'd8;
                    clk_cnt  <= 7'd0;
                    if (glyph_col == 3'd5) begin
                        glyph_col <= 3'd0;
                        if (disp_idx == 6'd63) begin
                            ret_state <= ST_IDLE;
                        end else begin
                            disp_idx  <= disp_idx + 6'd1;
                            ret_state <= ST_SEND_DATA;
                        end
                    end else begin
                        glyph_col <= glyph_col + 3'd1;
                        ret_state <= ST_SEND_DATA;
                    end
                    state <= ST_SPI_SHIFT;
                end

                ST_SPI_SHIFT: begin
                    if (clk_cnt < CLK_DIV - 1) begin
                        clk_cnt <= clk_cnt + 7'd1;
                    end else begin
                        clk_cnt <= 7'd0;
                        if (oled_sclk == 1'b1) begin
                            oled_sclk <= 1'b0;
                            oled_sdin <= spi_byte[7];
                        end else begin
                            oled_sclk <= 1'b1;
                            spi_byte  <= {spi_byte[6:0], 1'b0};
                            if (spi_bit == 4'd1) begin
                                state <= ret_state;
                            end else begin
                                spi_bit <= spi_bit - 4'd1;
                            end
                        end
                    end
                end

                default: state <= ST_IDLE;
            endcase
        end
    end

endmodule
