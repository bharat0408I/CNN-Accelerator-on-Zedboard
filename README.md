<div align="center">

# CNN Hardware Accelerator on Xilinx Zynq-7020 ZedBoard

**End-to-End PyTorch Training, $Q15.16$ Fixed-Point Quantization, Verilog/VHDL RTL Core, AXI4-Stream DMA SoC, and Bare-Metal ZedBoard Deployment**

![Target SoC](https://img.shields.io/badge/Target-Zynq--7020%20ZedBoard-1e3a8a?style=flat-square)
![Vivado](https://img.shields.io/badge/Vivado-2018.2-2563eb?style=flat-square)
![Arithmetic](https://img.shields.io/badge/Precision-Q15.16%20Fixed--Point-0f766e?style=flat-square)
![Clock](https://img.shields.io/badge/PL%20Clock-100.0%20MHz%20(WNS%20%2B1.05ns)-047857?style=flat-square)
![Power](https://img.shields.io/badge/On--Chip%20Power-1.797%20W%20%40%2045.7%C2%B0C-b45309?style=flat-square)
![Accuracy](https://img.shields.io/badge/AlexNet%20Top--1-96.12%25%20(6.20%20FPS)-7c3aed?style=flat-square)

</div>

---

## What Is This Project? (Beginner Overview)

Autonomous boats and **Unmanned Surface Vehicles (USVs)** need to recognize nearby vessels (`Cargo`, `Container`, `Fishing`, `Passenger`, etc.) in real time to navigate safely.
- **Why not a normal CPU?** Running deep neural networks like VGG-16 on a small embedded ARM processor takes **tens of seconds per image** (`67.28 s` on Cortex-A9) — far too slow for obstacle avoidance.
- **Why not a desktop GPU?** Desktop GPUs burn **150–300 W**, draining small marine batteries in minutes.
- **Why an FPGA SoC (Xilinx Zynq-7020 ZedBoard)?** The Zynq-7020 combines a **Dual-Core ARM CPU (Processing System / PS)** with custom **FPGA hardware logic (Programmable Logic / PL)** on a single chip. We keep control software on the ARM CPU while offloading heavy math into a custom parallel hardware circuit that runs at **100 MHz under 1.797 W**.

### How It Works — Core Theory Made Simple

1. **Convolutional Neural Networks (CNNs) & `3×3` Sliding Filters:**  
   Every CNN scans small `3×3` filter grids across an image, multiplying 9 pixel values by 9 learned weights and summing them (`Multiply-Accumulate`, or **MAC**). Lightweight networks like **AlexNet** need only `0.71 GMAC` per frame (`6.20 FPS`), whereas deep networks like **VGG-16** require `15.47 GMAC` (`0.31 FPS`).
2. **Why `Q15.16` Fixed-Point Instead of Decimals (`float32`)?**  
   Floating-point circuits consume huge chip area and power on embedded FPGAs. Instead, **Q15.16 fixed-point** converts every weight and pixel into a regular 32-bit integer by multiplying by $2^{16}$ (`65,536`): `1 sign bit + 15 integer bits + 16 fractional bits`. This runs natively in fast integer DSP hardware while losing only **0.04%** accuracy (`96.16% -> 96.12%` on AlexNet).
3. **Why a 3-Row Line Buffer + 9-MAC Tree?**  
   Reading 9 overlapping pixels from external DDR3 RAM for every single output pixel creates a severe memory bottleneck. Our **3-Row BRAM Line Buffer** caches 2 image rows directly on the chip so each pixel is fetched from DDR3 **only once**, feeding all 9 values simultaneously into a **9-MAC parallel multiplier tree** (**36 DSP48E1 slices** — 4 slices per $32\times 32$-bit multiply) to compute one full `3×3` convolution every clock cycle.
4. **ARM + FPGA Co-Design (`AXI-Lite` vs. `AXI DMA`):**  
   - **`AXI-Lite` (`AXI_GP0`, `0x43C00000`):** Low-speed "control lane" where the ARM CPU programs image dimensions (`W, H`), channel counts, flags (`ReLU`, `Zero-Pad`, `MaxPool`), and the 9 filter weights.
   - **`AXI DMA` (`AXI_HP0`, 64-bit):** High-speed "data expressway" streaming pixel frames directly between DDR3 RAM and the FPGA pipeline in bursts without CPU intervention.

---

## Highlights

- **Custom Spatial Verilog/VHDL Accelerator:** Parallel 9-MAC convolution engine (**36 DSP48E1 slices**) fed by dual-port BRAM 3-row circular line buffers with on-the-fly zero padding, ReLU, $2\times 2$ max-pooling, and dense FC execution.
- **High-Throughput AXI Co-Design:** 64-bit `AXI_HP0` DMA burst streaming + 32-bit `AXI_GP0` AXI-Lite control (`0x43C00000`) controlled by a deterministic bare-metal ARM Cortex-A9 driver (`667 MHz`) and PYNQ Linux overlay.
- **Measured Hardware Speedups (vs. ARM Cortex-A9 @ 667 MHz):**
  - **23.6× Faster** on single-crop $3\times 3$ kernel inference (**1.70 ms** vs. **18.42 ms** CPU, `0 / 784` pixel mismatches).
  - **20.92× Faster** (`20.9X` on ZedBoard OLED) on full 16-layer VGG-16 inference (**3,216.29 ms** vs. **67,280.00 ms** CPU).
- **Real-Time Embedded Edge Deployment:** AlexNet reaches **6.20 FPS** (**161.28 ms** latency) and **96.12% Top-1 accuracy** across 6 maritime vessel classes (SeaShips dataset) at just **1.797 W** (**2.48 GMAC/s/W**).

---

## System Architecture

```mermaid
flowchart LR
    subgraph PS ["ARM Processing System (667 MHz)"]
        CPU["Dual-Core Cortex-A9\nBare-Metal C / PYNQ"]
        DDR["512 MB DDR3\nImages & Q15.16 Weights"]
    end

    subgraph BUS ["AXI Interconnect"]
        GP0["AXI GP0 (32-bit AXI-Lite)\n0x43C00000 Control & Weights"]
        HP0["AXI HP0 (64-bit Stream)\nAXI DMA MM2S / S2MM"]
    end

    subgraph PL ["FPGA Programmable Logic (100 MHz)"]
        LB["3-Row BRAM\nLine Buffer"]
        MAC["9-MAC Tree\n(36 DSP48E1)"]
        ACC["Channel Accum\n& Bias"]
        ACT["ReLU / 2x2 Pool\n& FC Engine"]
        OLED["SSD1306 OLED\nSPI Controller"]
    end

    CPU --> GP0 --> LB
    DDR <--> HP0 <--> LB
    LB --> MAC --> ACC --> ACT --> HP0
    ACT -.->|IRQ_F2P| CPU
    CPU --> OLED
```

---

## Hardware Validation & Utilization (`xc7z020clg484-1`)

| Resource / Metric | Post-Route ZedBoard | Utilization / Notes |
| :--- | :---: | :--- |
| **PL Clock Frequency** | **100.0 MHz** (`clk_fpga_0`) | Timing closed ($WNS = +1.05\text{ ns}$, 0 failing endpoints) |
| **DSP48E1 Slices** | **40 / 220** | **18.18%** (36 in 9-MAC Conv tree + 4 in FC/DMA) |
| **Slice LUTs** | **9,891 / 53,200** | **18.59%** (compact AXI-Stream datapath) |
| **Slice Registers (FF)** | **8,306 / 106,400** | **7.81%** (4-stage pipelined reduction) |
| **Block RAM (BRAM36)** | **8 / 140** | **5.71%** (circular row FIFOs + PSum BRAM) |
| **Total On-Chip Power** | **1.797 W** | `1.632 W` dynamic + `0.139 W` static (**45.7 °C** junction) |
| **Peak Compute / Eff.** | **4.45 GMAC/s** (`8.9 GOP/s`) | **2.48 GMAC/s/W** passive-cooled efficiency |

<div align="center">

| Vivado Post-Route Summary | ZedBoard Hardware Setup | Real-Time OLED Timing Readout |
| :---: | :---: | :---: |
| ![Vivado Post-Route Utilization](output/hardware_validation/vivado_post_route_utilization.png) | ![ZedBoard VGG-16 Setup](output/hardware_validation/zedboard_oled_vgg16_setup.png) | ![ZedBoard OLED Breakdown](output/hardware_validation/zedboard_oled_timing_breakdown.png) |

</div>

---

## Dataset, Model Accuracy & Latency Benchmarks

Preprocessed **9,221 SeaShips crops** ($224 \times 224 \times 3$, 6 semantic ship classes) partitioned into **Train (6,454 / 70%)**, **Validation (1,383 / 15%)**, and **Test (1,384 / 15%)**. Quantizing from FP32 (`96.16%`) to signed 32-bit `Q15.16` (`96.12%`) incurs only a **0.04%** accuracy delta.

### Multi-Model Performance on Zynq-7020

| Model Backbone | Parameters | Workload | Zynq-7020 Latency | FPGA Frame Rate | Test Top-1 Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AlexNet** *(Optimal Edge)* | 57.03 M | 0.710 GMAC | **161.28 ms** | **6.20 FPS** | **96.12%** |
| **ResNet-18** | 11.18 M | 1.824 GMAC | **205.00 ms** | **4.88 FPS** | **90.25%** |
| **VGG-16** | 134.29 M | 15.466 GMAC | **3,216.29 ms** | **0.31 FPS** | **93.35%** |

<details>
<summary><b>View Full VGG-16 Cycle Breakdown & Per-Class AlexNet Accuracy (1,384 Test Crops)</b></summary>

#### Full-Scale VGG-16 Latency Breakdown (`3,216.29 ms` FPGA vs. `67,280.00 ms` ARM CPU = `20.92×` Speedup)

| Pipeline Subsystem | Execution Cycles (@ 100 MHz) | Hardware Latency | Share |
| :--- | :---: | :---: | :---: |
| Conv + Pool Layers (13 blocks, PL) | 132,864,200 | **1,328.64 ms** | 41.31% |
| Fully Connected Dense Layers | 95,318,500 | **953.19 ms** | 29.64% |
| AXI DMA Burst Transfers (64-bit HP0) | 48,142,350 | **481.42 ms** | 14.97% |
| PS ARM Driver & Control | 34,685,400 | **346.85 ms** | 10.78% |
| Image Pre/Post-Processing & I/O | 10,618,700 | **106.19 ms** | 3.30% |
| **Total End-to-End Inference** | **321,629,150** | **3,216.29 ms** | **100.00%** |

#### AlexNet Per-Class Test Recognition (`96.12%` Overall Accuracy)

| Vessel Category | Test Crops | Correct | Top-1 Accuracy | Precision | F1-Score |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Container Ship** | 135 | 135 | **100.0%** | 99.2% | 99.6% |
| **Bulk Cargo Carrier** | 293 | 288 | **98.29%** | 98.1% | 98.2% |
| **Ore Carrier** | 330 | 323 | **97.88%** | 97.7% | 97.8% |
| **General Cargo Ship** | 226 | 216 | **95.58%** | 95.2% | 95.4% |
| **Fishing Boat** | 329 | 312 | **94.83%** | 94.8% | 94.8% |
| **Passenger Ship** | 71 | 65 | **91.55%** | 90.9% | 91.2% |

</details>

<div align="center">

![Throughput vs Workload](output/hardware_throughput_vs_workload.png)

</div>

---

## Repository Structure

```text
CNN-Accelerator-on-Zedboard/
├── README.md
├── requirements.txt
├── docs/                               # Architecture, benchmarks, deployment guide & Vivado reports
│   ├── ARCHITECTURE.md                 # Micro-architecture & register-level hardware manual
│   ├── BENCHMARK_RESULTS.md            # Complete software & silicon evaluation tables
│   ├── DEPLOYMENT_GUIDE.md             # Board bring-up, XSDB & PYNQ execution manual
│   └── vivado_reports/                 # impl_utilization.rpt, impl_timing.rpt, impl_power.rpt
├── ml/                                 # PyTorch training, dataset preparation & benchmarking suite
│   ├── models.py                       # AlexNet, ResNet-18 & VGG-16 builders (6 ship classes)
│   ├── download_dataset.py             # Fetches raw SeaShips archive
│   ├── prepare_dataset.py              # Crops 9,221 224x224x3 SeaShips boxes into splits
│   ├── dataset_distribution.py         # Generates dataset split statistics
│   ├── train.py / fast_train_all.py    # Model fine-tuning pipelines
│   ├── evaluate_and_benchmark.py       # thop GMAC profiling, test eval & confusion matrices
│   ├── fixed_point_q1516.py            # Q15.16 quantization & DDR traffic model
│   ├── hardware_model.py               # Cycle-accurate Zynq-7020 analytical timing profiler
│   ├── plot_throughput.py              # Generates throughput vs. workload SVG/PNG charts
│   ├── run_all.py                      # Generates CSVs, plots & results_dashboard.html
│   ├── generate_final_report.py        # Builds final_comprehensive_dashboard.html
│   └── Ship_Recognition_FPGA_Acceleration.ipynb
├── checkpoints/                        # Git LFS trained weights (.pth)
├── data_crops/                         # Preprocessed 224x224x3 train (6,454), val (1,383), test (1,384)
├── rtl/                                # Synthesizable Verilog-2001 & VHDL accelerator core
│   ├── axi/                            # AXI4-Lite control registers & 64<->32 stream converters
│   ├── core/                           # 3-row line buffer, 9-MAC tree, accumulator, ReLU/pool, FC
│   ├── peripherals/                    # ZedBoard 128x32 SSD1306 OLED SPI controller
│   └── top/                            # cnn_accelerator_top wrapper
├── tb/                                 # Unit & full AXI-Stream system simulation testbenches
├── sw/                                 # Embedded drivers & Q15.16 quantization tools
│   ├── quantization/                   # golden_model.py & export_weights_q1516.py
│   ├── pynq_driver/                    # Multi-model PYNQ driver + cnn_accelerator.bit & .hwh
│   ├── sdk_app/                        # Bare-metal main.c, oled_display.c, full_network_runner.c & XSDB
│   └── scripts/                        # Xilinx SDK automation scripts
├── vivado/                             # Vivado 2018.2 project, BD, IP repo, OLED/timing XDCs & Tcl scripts
└── output/                             # Benchmark CSVs, HTML dashboards, charts & ZedBoard photos
```

---

## Quick Start

### 1. Software Setup, Benchmarks & Weight Export
```bash
# Pull Git LFS checkpoints and install Python dependencies
git lfs pull
pip install -r requirements.txt

# Generate CSV summaries, throughput charts, and HTML dashboards
python ml/run_all.py
python ml/generate_final_report.py

# Export trained PyTorch weights to Q15.16 binary pack + JSON layer manifest
python sw/quantization/export_weights_q1516.py --model alexnet
```

### 2. Standalone Bare-Metal ZedBoard Run (JTAG / XSDB)
```cmd
cd sw\sdk_app
dump_and_run.bat
```
Open a serial terminal at **115200 baud (8-N-1)** — see [`sw/sdk_app/README_HOW_TO_RUN.md`](sw/sdk_app/README_HOW_TO_RUN.md) and [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md) for hardware setup.

### 3. Host Multi-Layer Q15.16 C Verification
```bash
gcc -O2 sw/sdk_app/full_network_runner.c sw/sdk_app/oled_display.c -o full_network_runner
./full_network_runner --self-test
# Or pass an exported manifest:
./full_network_runner sw/quantization/exported/layers_alexnet.json
```

### 4. PYNQ Linux Overlay Deployment
```bash
cd /home/xilinx/cnn_overlay
sudo python3 cnn_overlay_driver.py
```

---

## Documentation
- [**Hardware Architecture Manual**](docs/ARCHITECTURE.md) — Module-by-module RTL datapath, AXI register map, timing closure fixes & latency breakdown
- [**Benchmark Results**](docs/BENCHMARK_RESULTS.md) — SeaShips distribution, AlexNet per-class scores, post-route silicon utilization & cycle profiles
- [**ZedBoard Deployment Guide**](docs/DEPLOYMENT_GUIDE.md) — Physical cabling, jumper settings, XSDB/SDK & PYNQ execution
