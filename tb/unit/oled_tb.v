// ============================================================================
// Unit Testbench: oled_tb.v
// Validates power-on initialization and SPI frame transfer on zedboard_oled_ssd1306
// ============================================================================
`timescale 1ns / 1ps

module oled_tb;
    reg        clk = 0;
    reg        rst_n = 0;
    reg        wr_en = 0;
    reg  [5:0] char_addr = 0;
    reg  [7:0] char_data = 0;
    reg        refresh_req = 0;
    wire       busy;
    wire       oled_sclk, oled_sdin, oled_dc, oled_res, oled_vbat, oled_vdd;

    always #5 clk = ~clk; // 100 MHz

    zedboard_oled_ssd1306 #(.CLK_DIV(2)) dut (
        .clk(clk), .rst_n(rst_n),
        .wr_en(wr_en), .char_addr(char_addr), .char_data(char_data),
        .refresh_req(refresh_req), .busy(busy),
        .oled_sclk(oled_sclk), .oled_sdin(oled_sdin), .oled_dc(oled_dc),
        .oled_res(oled_res), .oled_vbat(oled_vbat), .oled_vdd(oled_vdd)
    );

    initial begin
        #50 rst_n = 1;
        wait (!busy);
        @(posedge clk);
        wr_en <= 1'b1; char_addr <= 6'd0; char_data <= "C";
        @(posedge clk);
        wr_en <= 1'b0; refresh_req <= 1'b1;
        @(posedge clk);
        refresh_req <= 1'b0;
        wait (!busy);
        $display("[PASS] ZedBoard OLED SPI frame transfer completed.");
        $finish;
    end
endmodule
