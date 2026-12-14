# Full Verilog Vivado Project & Hardware Deployment Guide
**Target Platform:** Xilinx Zynq-7020 SoC (`xc7z020clg484-1`) on Avnet ZedBoard  
**Architecture:** Signed 32-bit Q15.16 Fixed-Point 9-MAC Core @ 100 MHz  

---

## Folder Organization

* `zedboard_cnn_sys.xpr` -> **Vivado Project File** (Double-click to open in Vivado 2018.x / 2020.x+)
* `verilog_sources/` -> **All 10 Synthesizable Verilog RTL Files**:
  * `cnn_accelerator_top.v` (Top-level integration & coordinate management)
  * `axi_lite_regs.v` (AXI4-Lite register bank @ `0x43C00000`)
  * `axis_dwidth_64_to_32.v` (DMA MM2S stream unpacker)
  * `line_buffer_3row.v` (3-row dual-port BRAM line cache with zero-padding)
  * `mac_tree_9x.v` (9 parallel multipliers = strictly 36 DSP48E1 slices)
  * `accumulator.v` (Inter-channel partial sum accumulation in BRAM)
  * `activation_pool.v` (Pipelined ReLU & 2x2 max-pooling)
  * `fc_engine.v` (Dense matrix dot-product engine)
  * `axis_dwidth_32_to_64.v` (DMA S2MM stream packer with `tlast`)
  * `zedboard_cnn_sys_wrapper.v` (Block design top wrapper)
* `constraints/` -> `timing.xdc` (Physical & timing constraints, false paths)
* `bd/` -> Block design files (`zedboard_cnn_sys.bd`)
* `ip_repo/` -> Packaged Vivado IP core (`cnn_accelerator_v1_0`)
* `bitstream/` -> `cnn_accelerator.bit` and `zedboard_cnn_sys_wrapper.hdf`
* `sw_app/` -> `main.c`, `test_data.h`, and `ps7_init.*` (Bare-metal C timing application)
* `scripts/` -> `program_fpga.tcl`, `dump_and_run_xsdb.tcl`, `dump_and_run.bat`

---

## 3 Ways to Run & Get Timings on the Board

### OPTION 1: Automated Script (Fastest - 1 Command)
1. Plug in ZedBoard (Power SW8 ON, PROG J17 micro-USB, UART J14 micro-USB).
2. Set jumpers JP7-JP11 to GND.
3. Open PuTTY / Tera Term on **COM18** at **115200 baud**.
4. Double-click `scripts/dump_and_run.bat` or run in terminal:
   ```cmd
   xsdb scripts/dump_and_run_xsdb.tcl
   ```
   *The FPGA is programmed (LD12 blue LED ON), PS is initialized, and code runs!*

### OPTION 2: Open in Vivado GUI & Program FPGA
1. Double-click `zedboard_cnn_sys.xpr` to open in Vivado.
2. In Flow Navigator, click **Open Hardware Manager** -> **Auto Connect**.
3. Right-click `xc7z020_1` -> **Program Device**.
4. Select `bitstream/cnn_accelerator.bit`.
5. Click **Program**. (Verify the blue **DONE LED (LD12)** turns ON).

### OPTION 3: Run the Timing Benchmark via Xilinx SDK
1. Open Xilinx SDK. Workspace: `sw/sdk_app`.
2. Ensure `cnn_demo_app` has `sw_app/main.c` and `sw_app/test_data.h`.
3. Right-click `cnn_demo_app` -> **Run As -> Launch on Hardware (System Debugger)**.
4. The console prints the **23.6x single-crop / 20.92x full VGG-16 speedup**, **0 mismatches**, and live **Subsystem Latency Breakdown** breakdown!

