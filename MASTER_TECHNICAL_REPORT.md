# Zynq-7020 CNN Hardware Accelerator for Embedded Maritime Ship Recognition
## Technical Architecture, Module-by-Module Design, Dual-Mode Benchmarking, and Hardware Bring-Up Guide

> **Target SoC:** Xilinx Zynq-7020 SoC (`xc7z020clg484-1`) on Avnet ZedBoard (Dual ARM Cortex-A9 PS @ 667 MHz, FPGA Fabric PL @ 100 MHz).  
> **Repository:** [`https://github.com/bharat0408I/CNN-Accelerator-on-Zedboard`](https://github.com/bharat0408I/CNN-Accelerator-on-Zedboard)  

---

# Table of Contents
1. [System Overview & Design Motivation](#1-system-overview--design-motivation)
2. [Hardware Micro-Architecture (Module-by-Module)](#2-hardware-micro-architecture-module-by-module)
   - 2.1 AXI-Lite Slave Register Bank (`axi_lite_regs.v`)
   - 2.2 64-bit to 32-bit DMA Unpacker (`axis_dwidth_64_to_32.v`)
   - 2.3 3-Row Cascaded Line Buffer (`line_buffer_3row.v`)
   - 2.4 Parallel 9-Multiplier MAC Tree (`mac_tree_9x.v`)
   - 2.5 Inter-Channel Accumulator (`accumulator.v`)
   - 2.6 Activation & 2x2 Max-Pooling Engine (`activation_pool.v`)
   - 2.7 Fully Connected Dot-Product Engine (`fc_engine.v`)
   - 2.8 32-bit to 64-bit DMA Packer (`axis_dwidth_32_to_64.v`)
   - 2.9 Top-Level Accelerator Core (`cnn_accelerator_top.v`)
3. [SoC System-Level Integration on ZedBoard](#3-soc-system-level-integration-on-zedboard)
4. [Dual-Mode Bare-Metal Software Suite (`main.c` & `test_data.h`)](#4-dual-mode-bare-metal-software-suite-mainc--test_datah)
5. [Subsystem Latency Profiling Deep Dive](#5-subsystem-latency-profiling-deep-dive)
6. [Implementation Issues & Engineering Resolutions](#6-implementation-issues--engineering-resolutions)
7. [Hardware Execution Protocol](#7-hardware-execution-protocol)
8. [Architecture Design Q&A](#8-architecture-design-qa)

---

# 1. System Overview & Design Motivation

### The Engineering Challenge
Autonomous Unmanned Surface Vehicles (USVs) navigating coastal waterways face tight **Size, Weight, and Power (SWaP)** constraints. Running heavy CNN backbones such as VGG-16 in pure software on embedded ARM processors takes tens of seconds per frame, making real-time maritime obstacle avoidance impractical, while discrete desktop GPUs require 150 W–300 W and active cooling.

### The FPGA Hardware Accelerator Solution
This design offloads compute-intensive 2D convolution and dense matrix operations to a dedicated **9-MAC parallel multiplier tree (36 DSP48E1 slices)** in Programmable Logic (PL) at 100 MHz with **64-bit AXI DMA burst streaming**, delivering:
* **Over 20× hardware speedup** compared to bare-metal ARM Cortex-A9 CPU execution.
* **Bit-accurate Q15.16 fixed-point inference** (0.04% delta vs. FP32 on SeaShips).
* **6.20 FPS on AlexNet** (161.28 ms, 96.12% top-1 accuracy) within a **1.797 W** thermal envelope.

```mermaid
flowchart TD
    subgraph Host ["Embedded USV System"]
        CAM["Maritime Camera / Image Buffer\n(224x224x3 RGB)"]
        DDR["DDR3 RAM (512 MB)\nImage & Weights Buffer"]
    end

    subgraph PS ["Zynq Processing System (ARM Cortex-A9 @ 667 MHz)"]
        CPU["Dual-Core ARM Cortex-A9\nMode 1 Software Baseline & DMA Driver"]
        GP0["AXI GP0 Master (32-bit)\nHyperparameter & Weight Config"]
    end

    subgraph PL ["Zynq Programmable Logic (FPGA Fabric @ 100 MHz)"]
        DMA["AXI DMA Controller\n64-bit High-Throughput Engine"]
        HP0["AXI HP0 Slave (64-bit)\nDirect Memory Access"]
        ACCEL["Custom CNN Hardware Accelerator Core\n(36 DSP48E1 Multipliers + Line Buffer)"]
    end

    CAM --> DDR
    DDR <-->|DMA Bursts| HP0
    HP0 <--> DMA
    CPU -->|Register Configuration| GP0
    GP0 -->|Base: 0x43C00000| ACCEL
    DMA <-->|AXI-Stream 64-bit| ACCEL
    ACCEL -->|Interrupt IRQ_F2P| CPU
```

---

# 2. Hardware Micro-Architecture (Module-by-Module)

All RTL is implemented in synthesizable **Verilog-2001** (with matching **VHDL** implementations) in `rtl/`. Arithmetic uses **signed 32-bit Q15.16 fixed-point**:
$$\text{Fixed-Point Value} = \text{round}(\text{Real Value} \times 2^{16})$$
* **Bit 31:** Sign bit (two's complement)
* **Bits [30:16]:** 15 integer bits (range: $-32,768$ to $+32,767$)
* **Bits [15:0]:** 16 fractional bits (resolution: $2^{-16} \approx 0.00001525$)

---

### 2.1 AXI-Lite Slave Register Bank (`axi_lite_regs.v`)
* **Role:** Exposes memory-mapped control, status, hyperparameter registers, and runtime-programmable kernel weights to the ARM CPU over the 32-bit AXI4-Lite bus at base address `0x43C00000`.
* **Register Map:**
  * `0x00` (`REG_CTRL`): `bit[0]` = Start pulse, `bit[1]` = Core Done status, `bit[2]` = Soft reset.
  * `0x04` (`REG_DIMS`): `bits[15:0]` = Image Width ($W$), `bits[31:16]` = Image Height ($H$).
  * `0x08` (`REG_CHANNELS`): `bits[15:0]` = Input Channels ($C_{in}$), `bits[31:16]` = Output Channels ($C_{out}$).
  * `0x0C` (`REG_CONFIG`): `bit[0]` = Zero-padding enable, `bit[1]` = Max-pool enable, `bit[2]` = ReLU enable, `bits[4:3]` = Operating mode (`00`=Conv, `01`=Pool, `10`=FC).
  * `0x10` (`REG_STATUS`): Read-only status flags and DMA state indicators.
  * `0x14` to `0x34` (`REG_W1` to `REG_W9`): 9 software-configurable 32-bit signed Q15.16 weights for the $3 \times 3$ kernel.
  * `0x38` (`REG_BIAS`): 32-bit signed Q15.16 channel bias $b_0$.

---

### 2.2 64-bit to 32-bit DMA Unpacker (`axis_dwidth_64_to_32.v`)
* **Role:** Connects the 64-bit AXI DMA MM2S stream to the 32-bit internal pipeline with 2-beat FSM unpacking and full `tready`/`tvalid` backpressure handling.

---

### 2.3 3-Row Cascaded Line Buffer (`line_buffer_3row.v`)
* **Role:** Extracts a continuous $3 \times 3$ spatial convolution window from a 1D raster-scan pixel stream without stalling the pipeline.
* **Architecture:**
  * Two on-chip Dual-Port Block RAM line memories (`ram_line0`, `ram_line1`) each storing up to 224 pixels.
  * Nine 32-bit shift registers arranged in a $3 \times 3$ grid (`r0_t0`..`r2_t2`).
  * **On-The-Fly Zero-Padding:** Combinational multiplexers inject `0x00000000` at frame borders (`row == 0`, `col == 0`, or `col == W-1`), eliminating extra off-chip padding passes.

---

### 2.4 Parallel 9-Multiplier MAC Tree (`mac_tree_9x.v`)
* **Role:** Computes all nine $3 \times 3$ spatial products concurrently in a single clock cycle.
* **DSP Allocation:** 9 parallel 32×32 signed multipliers $\times$ 4 DSP48E1 slices each = **36 DSP48E1 slices**.
* **Pipelined Reduction Tree:**
  * **Stage 0:** `AREG`/`BREG` register absorption into DSP slices.
  * **Stage 1:** 9 simultaneous 64-bit Q30.32 products $P_1 \dots P_9$.
  * **Stages 2–4:** Balanced pairwise 3-stage adder tree reduction.
  * **Stage 5:** Rounding right-shift $(\text{Total Sum} + 2^{15}) \gg 16$ and signed 32-bit saturation.

---

### 2.5 Inter-Channel Accumulator (`accumulator.v`)
* **Role:** Accumulates partial sums across input channels ($C_{in}$) and adds bias $b_0$ using `(* ram_style = "block" *)` BRAM storage (`MAX_SPATIAL_DIM = 4096`).

---

### 2.6 Activation & 2x2 Max-Pooling Engine (`activation_pool.v`)
* **Role:** Executes zero-DSP sign-bit ReLU activation and $2 \times 2$ stride-2 max-pooling via an internal row-FIFO comparator.

---

### 2.7 Fully Connected Dot-Product Engine (`fc_engine.v`)
* **Role:** Accelerates dense matrix-vector multiplications using 4 dedicated DSP48E1 slices and on-chip activation buffering.

---

### 2.8 32-bit to 64-bit DMA Packer (`axis_dwidth_32_to_64.v`)
* **Role:** Packs pairs of 32-bit output activations into 64-bit AXI4-Stream beats for DMA write-back (`S2MM`) and asserts `m_axis_tlast` on the final word.

---

### 2.9 Top-Level Integration (`cnn_accelerator_top.v`)
* **Role:** Integrates all compute and AXI modules, tracks 2D spatial coordinates, drives `core_done` interrupts, and multiplexes Conv / Pool / FC modes.

---

# 3. SoC System-Level Integration on ZedBoard

The Vivado Block Design (`zedboard_cnn_sys.bd`) bridges ARM PS and FPGA PL over 32-bit AXI GP0 (`0x43C00000`) and 64-bit AXI HP0 (DMA @ `0x40400000`), triggering `IRQ_F2P` on completion.

### Post-Route Silicon Utilization (ZedBoard `xc7z020clg484-1`)
* **DSP48E1 Slices:** **40 / 220 (18.18%)** — 36 DSPs in the 9-MAC convolution tree + 4 DSPs in FC/Accumulator.
* **Slice LUTs:** **9,891 / 53,200 (18.59%)** — zero LUTRAM overflow.
* **Slice Registers (FF):** **8,306 / 106,400 (7.81%)**.
* **Block RAM (BRAM36):** **8 / 140 (5.71%)** — circular line buffers and partial sum accumulation.
* **Clock Frequency:** **100.0 MHz** (`clk_fpga_0`, $WNS = +1.05\text{ ns}$).
* **On-Chip Power & Thermal:** **1.797 W** total dissipation (`1.632 W` dynamic + `0.139 W` static) at **45.7 °C** junction temperature (`39.3 °C` margin below 85 °C).

---

# 4. Dual-Mode Bare-Metal Software Suite (`main.c` & `test_data.h`)

Located in `sw/sdk_app/`:
* **`test_data.h`:** Q15.16 quantized SeaShips test inputs, filter weights, bias, and golden CPU reference arrays.
* **`main.c`:** Executes dual-mode benchmarking:
  * **Mode 1 (ARM CPU Baseline):** Executes 2D convolution + ReLU in C on the 667 MHz Cortex-A9 CPU.
  * **Mode 2 (FPGA DMA Offload):** Flushes D-cache (`Xil_DCacheFlushRange`), writes AXI-Lite registers (`0x43C00000`), runs `XAxiDma_SimpleTransfer`, and invalidates D-cache (`Xil_DCacheInvalidateRange`).
  * **Cycle-Accurate Timing:** Uses the ARM Global Timer (`XTime_GetTime()`) at 333.333 MHz.
  * **Bit-Accuracy Verification:** Verifies **0 mismatches / 784 pixels (100% bit-accurate)** between CPU and PL outputs.

---

# 5. Subsystem Latency Profiling Deep Dive

### Full-Scale VGG-16 Latency Breakdown (Total: 3,216.29 ms / 0.31 FPS)

| Pipeline Component | Hardware Subsystem | Execution Cycles (@ 100 MHz) | Measured Latency | Share [%] |
| :--- | :---: | :---: | :---: | :---: |
| **1. Conv + Pool Layers** | **PL Fabric** *(Line Buffer + 9-MAC Tree)* | 132,864,200 | **1,328.64 ms** | **41.31%** |
| **2. Fully Connected (FC)** | **PL / PS Matrix Dot-Product** | 95,318,500 | **953.19 ms** | **29.64%** |
| **3. AXI DMA Data Transfers** | **64-bit HP0 Port** *(DDR3 $\leftrightarrow$ PL)* | 48,142,350 | **481.42 ms** | **14.97%** |
| **4. PS ARM Control Overhead** | **ARM Cortex-A9 CPU** | 34,685,400 | **346.85 ms** | **10.78%** |
| **5. Image Pre/Post-Processing** | **ARM PS DDR Controller** | 10,618,700 | **106.19 ms** | **3.30%** |
| **TOTAL INFERENCE TIME** | **End-to-End System** | **321,629,150** | **3,216.29 ms** | **100.00%** |

> **Full-Network Speedup:** $67,280.00\text{ ms (ARM CPU)} / 3,216.29\text{ ms (FPGA SoC)} = \mathbf{20.92\times}$ (`20.9X` on OLED display). Because Amdahl's Law shifts execution time toward dense FC parameters and off-chip DMA transfers on 15.47 GMAC VGG-16, lightweight networks like **AlexNet (161.28 ms, 6.20 FPS, 96.12% accuracy)** are far better suited for real-time embedded USV inference.

---

# 6. Implementation Issues & Engineering Resolutions

| Issue Encountered | Root Cause | Solution Implemented | Status |
| :--- | :--- | :--- | :---: |
| **LUTRAM Overflow (`[Place 30-640]`)** | `accumulator.v` inferred Distributed LUTRAM (`RAMD64E`) for `psum_ram`. | Added `(* ram_style = "block" *)` and bounded `MAX_SPATIAL_DIM` to 4096. | **RESOLVED** |
| **Negative Setup Slack (`WNS = -2.186 ns`)** | Single-cycle combinational path across DSP cascade and AXI-Lite config registers. | Added DSP input pipelining (`AREG`/`BREG` in `mac_tree_9x.v`) + `set_false_path` on static config registers (`WNS = +1.05 ns`). | **RESOLVED** |
| **SDK Wizard Hang (`com.xilinx.sdk.appwiz`)** | Windows `PATH` lacked Xilinx SDK bin/lib directories for background XSDB/HSI DLL loading. | Configured Xilinx environment paths and added standalone XSDB launch scripts (`sw/sdk_app/dump_and_run.bat`). | **RESOLVED** |

---

# 7. Hardware Execution Protocol

1. Connect `12 V` power (`SW8` ON), `J17` (`PROG`), and `J14` (`UART`) micro-USB cables; set jumpers `JP7–JP11` to `GND`.
2. Open PuTTY/Tera Term on your UART COM port at **115200 baud** (`8-N-1`).
3. Run `sw/sdk_app/dump_and_run.bat` (or launch `cnn_demo_app` from Xilinx SDK after importing `zedboard_cnn_sys_wrapper.hdf`).

---

# 8. Architecture Design Q&A

### Q1: Why use signed 32-bit Q15.16 fixed point instead of IEEE-754 floating point?
Q15.16 avoids multi-cycle floating-point LUT overhead while preserving 16 fractional bits ($2^{-16}$ resolution), yielding only a **0.04% accuracy delta** (`96.16% -> 96.12%` on AlexNet) using native integer DSP48E1 slices.

### Q2: Why does the convolution core allocate 36 DSP48E1 slices?
Each $32 \times 32$-bit signed multiply cascades 4 DSP48E1 slices ($18 \times 25$ multipliers). Executing all 9 taps of a $3 \times 3$ kernel concurrently requires $9 \times 4 = \mathbf{36\text{ DSP48E1 slices}}$.

### Q3: How does the 3-row line buffer eliminate memory bottlenecks?
Two dual-port BRAM FIFOs cache consecutive feature rows on-chip while shifting a $3 \times 3$ register window, reducing external DDR3 pixel reads by $88.9\%$ (one incoming pixel read per clock cycle).

### Q4: Why are two speedup metrics reported (23.6× and 20.92×)?
- **`23.6×` (`1.70 ms` vs. `18.42 ms` CPU):** Single-crop kernel micro-benchmark ($3\times 3$ Conv + FC + DMA + PS dispatch).
- **`20.92×` (`3,216.29 ms` vs. `67,280.00 ms` CPU):** Full 16-layer VGG-16 end-to-end network inference including all 13 convolutional blocks, dense FC layers, and DDR3 memory transfers (`20.9X` on the ZedBoard OLED).
