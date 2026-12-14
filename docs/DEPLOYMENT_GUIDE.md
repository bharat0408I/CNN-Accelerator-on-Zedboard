# ZedBoard Hardware Execution & Deployment Guide

> **Target Hardware:** Avnet ZedBoard — Xilinx Zynq-7020 SoC (`xc7z020clg484-1`)  
> **FPGA Fabric Clock:** 100.0 MHz | **ARM CPU Clock:** 667 MHz  

---

## 1. Prerequisites
Ensure you have:
- **Avnet ZedBoard** (`xc7z020clg484-1`) + 12 V 3 A power supply (`SW8`).
- **2 Micro-USB cables**:
  - **Cable 1 (`J17 - PROG`):** Digilent USB-JTAG programmer.
  - **Cable 2 (`J14 - UART`):** USB-to-UART serial bridge (115200 baud).
- **Boot Mode Jumpers (`JP7–JP11`)**: Set all to **GND (JTAG mode)**.
- **Xilinx Vivado / SDK 2018.2** (bare-metal JTAG flow) or **PYNQ Linux SD card** (Python overlay flow).

---

## 2. System Architecture & Resource Summary

```mermaid
flowchart LR
    PS["ARM Cortex-A9 PS\n(667 MHz)\nBare-Metal Driver"]
    GP0["AXI GP0\n(32-bit AXI-Lite)"]
    HP0["AXI HP0\n(64-bit High-Perf)"]
    DDR["DDR3 RAM\n(512 MB)"]
    DMA["AXI DMA\n(Direct Mode)"]
    LB["3-Row Line Buffer\n(Dual BRAM)"]
    MAC["9-MAC Tree\n(36 DSP48E1)"]
    ACC["Channel Accumulator\n(BRAM)"]
    ACT["ReLU & 2x2 MaxPool\nEngine"]

    PS -->|AXI-Lite Config| GP0
    GP0 -->|0x43C00000| LB
    DDR <-->|Burst Stream| HP0
    HP0 <-->|64-bit DMA| DMA
    DMA -->|64-to-32 Unpack| LB
    LB -->|3x3 Window| MAC
    MAC -->|Sum| ACC
    ACC -->|Accumulated PSum| ACT
    ACT -->|32-to-64 Pack| DMA
    ACT -->|Done Interrupt| PS
```

### Post-Route Utilization (`xc7z020`)
- **DSP48E1 Multipliers:** **36 DSPs** (9-MAC Tree) + **4 DSPs** (Accumulator/FC) = **40 / 220 DSPs (18.18%)**.
- **Slice LUTs:** **9,891 / 53,200 (18.59%)**.
- **Slice Registers (FF):** **8,306 / 106,400 (7.81%)**.
- **Block RAM:** **8 BRAM36 tiles / 140 (5.71%)** for line buffering & partial sums.
- **Clock Frequency:** **100.0 MHz** (Slack $WNS = +1.05\text{ ns}$).
- **Total Power & Thermal:** **1.797 W** (`1.632 W` dynamic + `0.139 W` static) at **45.7 °C** junction temperature.

---

## 3. Mode 1 (CPU) vs. Mode 2 (FPGA PL) Benchmark

| Feature | Mode 1: ARM CPU Baseline | Mode 2: FPGA PL Accelerator | Notes |
| :--- | :--- | :--- | :--- |
| **Execution Engine** | ARM Cortex-A9 CPU (C loops) | FPGA PL Core (9-MAC Tree) | Hardware offload over AXI DMA |
| **Multiply Architecture** | Sequential single-multiply loop | **9 DSP multiplications in 1 cycle** | $9\times$ spatial parallelism |
| **Data Flow** | CPU L1/L2 cache reads from DDR | 64-bit AXI DMA burst streaming | Single pixel fetch per cycle via line buffers |
| **Single-Crop Latency** | `18.42 ms` ($28\times 28$ tile) | **1.70 ms total (`0.78 ms` Conv2D)** | **23.6× Speedup** *(20.92× full VGG-16)* |
| **Bit Accuracy** | Reference Q15.16 output | **100% Bit-accurate match to CPU** | 0 / 784 pixel mismatches |

---

## 4. Step-by-Step Board Execution Instructions

### Option A: Automated XSDB Flow (`sw/sdk_app/dump_and_run.bat`)
1. Connect both micro-USB cables (`PROG J17` and `UART J14`), set `JP7–JP11` to `GND`, and power ON `SW8`.
2. Open PuTTY or Tera Term on your identified UART COM port at **115200 baud** (`8-N-1`, no flow control).
3. Run:
   ```cmd
   cd sw\sdk_app
   dump_and_run.bat
   ```
   Verify the blue **DONE LED (`LD12`)** turns ON and timing results print to your UART console.

### Option B: Xilinx SDK 2018.2 GUI
1. Launch Xilinx SDK (`C:\Xilinx\SDK\2018.2\bin\xsdk.bat`) and point workspace to `<repo_root>\sw\sdk_workspace`.
2. Import hardware platform from `sw/sdk_app/zedboard_cnn_sys_wrapper.hdf` and create/import the C application with `sw/sdk_app/main.c` and `sw/sdk_app/test_data.h`.
3. Click **Xilinx $\rightarrow$ Program FPGA** using `sw/sdk_app/cnn_accelerator.bit`.
4. Right-click the application $\rightarrow$ **Run As $\rightarrow$ Launch on Hardware (System Debugger)**.

### Option C: PYNQ Linux Overlay
1. Copy `sw/pynq_driver/` (`cnn_accelerator.bit`, `cnn_accelerator.hwh`, `cnn_overlay_driver.py`) to the ZedBoard SD card (`/home/xilinx/cnn_overlay/`).
2. Run:
   ```bash
   cd /home/xilinx/cnn_overlay
   sudo python3 cnn_overlay_driver.py
   ```
