// ============================================================================
// Module: fc_engine.v
// Description: Fully Connected (FC) Matrix-Vector MAC Acceleration Engine
//              with Fully Pipelined Synchronous BRAM & DSP Multiply-Accumulate.
// 
// Reproduces Section 4.1 & Table 6 of:
// "FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition"
// (Sensors 2026, 26, 1626)
// ============================================================================

`timescale 1ns / 1ps

module fc_engine #(
    parameter DATA_WIDTH      = 32,
    parameter MAX_INPUT_NODES = 4096
)(
    input  wire                   clk,
    input  wire                   rst,

    // Control signals
    input  wire                   start,
    input  wire [12:0]            vec_len, // Total nodes Nin
    input  wire [DATA_WIDTH-1:0]  bias_in, // Neuron bias bj
    input  wire                   relu_en,

    // Input activation loading
    input  wire [DATA_WIDTH-1:0]  act_in,
    input  wire                   act_valid,

    // Streaming weights from DMA
    input  wire [DATA_WIDTH-1:0]  w_in,
    input  wire                   w_valid,

    // Output neuron score
    output reg  [DATA_WIDTH-1:0]  fc_out,
    output reg                    fc_out_valid
);

    // On-chip BRAM to store the activation vector x
    (* ram_style = "block" *) reg signed [DATA_WIDTH-1:0] act_ram [0:MAX_INPUT_NODES-1];

    reg [12:0] act_wr_ptr;
    reg [12:0] act_rd_ptr;
    wire [12:0] target_len = (vec_len > 0) ? vec_len : MAX_INPUT_NODES;

    // Pipelining registers for high-frequency timing closure (100+ MHz)
    // Stage 1: Synchronous BRAM read and input weight registration
    reg signed [DATA_WIDTH-1:0] act_val_q;
    reg signed [DATA_WIDTH-1:0] w_in_q;
    reg                         vld_q;
    reg                         last_q;
    reg                         is_accumulating;

    // Stage 2: Pipelined DSP multiplication
    reg signed [63:0]           prod_64;
    reg                         vld_qq;
    reg                         last_qq;

    // Stage 3: Pipelined accumulation & saturation
    wire signed [31:0]          s_bias = bias_in;
    reg signed [63:0]           accum_64;
    localparam signed [63:0]    ROUND_HALF = 64'sd32768;
    reg signed [63:0]           shifted;

    // Activation loading process (Port A Write)
    always @(posedge clk) begin
        if (rst) begin
            act_wr_ptr <= 0;
        end else if (act_valid) begin
            act_ram[act_wr_ptr] <= act_in;
            if (act_wr_ptr == target_len - 1)
                act_wr_ptr <= 0;
            else
                act_wr_ptr <= act_wr_ptr + 1'b1;
        end
    end

    // Stage 1: Pipeline Fetch & Input Registration (Port B Read)
    always @(posedge clk) begin
        if (rst) begin
            act_rd_ptr      <= 0;
            act_val_q       <= 0;
            w_in_q          <= 0;
            vld_q           <= 0;
            last_q          <= 0;
            is_accumulating <= 0;
        end else begin
            if (start) begin
                act_rd_ptr      <= 0;
                is_accumulating <= 1'b1;
            end

            if (w_valid && is_accumulating) begin
                act_val_q <= act_ram[act_rd_ptr];
                w_in_q    <= w_in;
                vld_q     <= 1'b1;
                if (act_rd_ptr == target_len - 1) begin
                    last_q     <= 1'b1;
                    act_rd_ptr <= 0;
                end else begin
                    last_q     <= 1'b0;
                    act_rd_ptr <= act_rd_ptr + 1'b1;
                end
            end else begin
                vld_q  <= 1'b0;
                last_q <= 1'b0;
            end
        end
    end

    // Stage 2: DSP Multiplier Pipeline
    always @(posedge clk) begin
        if (rst) begin
            prod_64 <= 0;
            vld_qq  <= 0;
            last_qq <= 0;
        end else begin
            vld_qq  <= vld_q;
            last_qq <= last_q;
            if (vld_q) begin
                prod_64 <= $signed(act_val_q) * $signed(w_in_q);
            end
        end
    end

    // Stage 3: Pipelined Accumulation and Rounding/Saturation
    always @(posedge clk) begin
        if (rst) begin
            accum_64     <= 0;
            fc_out       <= 0;
            fc_out_valid <= 0;
        end else begin
            if (start) begin
                accum_64 <= { {16{s_bias[31]}}, s_bias, 16'd0 }; // Preload bias shifted left 16 (Q30.32)
            end

            if (vld_qq) begin
                accum_64 <= accum_64 + prod_64;

                if (last_qq) begin
                    shifted = (accum_64 + prod_64 + ROUND_HALF) >>> 16;

                    // Saturation to 32-bit signed integer
                    if (shifted > 64'sd2147483647)
                        shifted = 64'sd2147483647;
                    else if (shifted < -64'sd2147483648)
                        shifted = -64'sd2147483648;

                    // ReLU activation function
                    if (relu_en && (shifted < 0))
                        fc_out <= 32'd0;
                    else
                        fc_out <= shifted[31:0];

                    fc_out_valid <= 1'b1;
                end else begin
                    fc_out_valid <= 1'b0;
                end
            end else begin
                fc_out_valid <= 1'b0;
            end
        end
    end

endmodule
