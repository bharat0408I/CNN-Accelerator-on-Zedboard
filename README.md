# CNN Hardware Accelerator on Xilinx Zynq-7020 ZedBoard

End-to-end PyTorch training, 32-bit fixed-point ($Q15.16$) quantization, CPU/GPU benchmarking, and custom synthesizable Verilog/VHDL hardware acceleration for embedded maritime ship recognition on the **Xilinx Zynq-7020 SoC (`xc7z020clg484-1`)**.

Autonomous maritime vehicles need real-time vessel classification without burning desktop-GPU power (`150–300 W`) or waiting seconds per frame on an embedded CPU. This project splits the workload across the Zynq-7020 chip: the **ARM Cortex-A9 CPU (PS)** handles control, framing, and memory orchestration, while custom **FPGA logic (PL)** executes parallel $3\times 3$ convolutions (via a 3-row BRAM line buffer and a 36-DSP 9-MAC tree in `Q15.16` integer arithmetic) streamed over 64-bit `AXI DMA` bursts at `100 MHz` under **1.797 W**.

---

## 1. System Architecture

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

## 2. Repository Structure

```text
.
├── checkpoints/                        # Trained 6-class PyTorch weights (Git LFS: AlexNet, ResNet-18, VGG16)
├── data_crops/                         # Preprocessed 224x224x3 SeaShips crops (train: 6,454 | val: 1,383 | test: 1,384)
├── docs/                               # Architecture manual, benchmark tables, deployment guide & Vivado reports
│   ├── ARCHITECTURE.md
│   ├── BENCHMARK_RESULTS.md
│   ├── DEPLOYMENT_GUIDE.md
│   └── vivado_reports/                 # impl_utilization.rpt, impl_timing.rpt, impl_power.rpt
├── ml/                                 # PyTorch training, dataset preparation, quantization & benchmarking scripts
│   ├── models.py                       # AlexNet, ResNet-18 & VGG-16 builders (6 classes)
│   ├── download_dataset.py / prepare_dataset.py / dataset_distribution.py
│   ├── train.py / fast_train_all.py / evaluate_and_benchmark.py
│   ├── fixed_point_q1516.py / hardware_model.py / plot_throughput.py
│   ├── run_all.py / generate_final_report.py / create_notebook.py
│   └── Ship_Recognition_FPGA_Acceleration.ipynb
├── output/                             # Evaluation CSVs, confusion matrices, throughput plots, dashboards & hardware captures
│   └── hardware_validation/            # Vivado post-route report & ZedBoard OLED deployment photos
├── rtl/                                # Synthesizable Verilog-2001 & VHDL RTL modules
│   ├── core/                           # 3-row line buffer, 9-MAC tree, accumulator, ReLU/MaxPool, FC engine
│   ├── axi/                            # AXI4-Lite slave registers & 64<->32 AXI4-Stream width converters
│   ├── peripherals/                    # ZedBoard 128x32 SSD1306 OLED SPI controller
│   └── top/                            # Top-level cnn_accelerator_top wrapper
├── tb/                                 # Unit (including oled_tb.v) and full AXI-Stream system testbenches
├── sw/                                 # Embedded software & FPGA runtime drivers
│   ├── pynq_driver/                    # Multi-model PYNQ driver, cnn_accelerator.bit (4.04 MB) & .hwh
│   ├── quantization/                   # Golden Q15.16 model & export_weights_q1516.py (.bin + .json exporter)
│   ├── sdk_app/                        # Bare-metal C profiler (main.c), oled_display.c/.h, full_network_runner.c & XSDB scripts
│   └── scripts/                        # Xilinx SDK automation Tcl scripts
├── vivado/                             # Vivado 2018.2 project, block design Tcl scripts, IP repo, XDC constraints (+ OLED pinout)
├── ref/                                # Reference HDL/IP blocks
└── requirements.txt                    # Python dependencies
```

---

## 3. Dataset & Multi-Model Recognition Performance (SeaShips – 6 Classes)

From 7,000 SeaShips coastal surveillance images, **9,221 ship crops** ($224 \times 224 \times 3$) were extracted across 6 maritime categories (`ore_carrier`, `fishing_boat`, `bulk_cargo_carrier`, `general_cargo_ship`, `container_ship`, `passenger_ship`) and split into **Train (6,454 / 70%)**, **Validation (1,383 / 15%)**, and **Test (1,384 / 15%)**.

*(Raw `SeaShips29/` images are excluded from git due to size; run `python ml/download_dataset.py` to fetch the raw archive if needed. All preprocessed `data_crops/` and trained `checkpoints/*.pth` via Git LFS are included.)*

### Model Comparison on Zynq-7020

| Model Backbone | Parameters | Workload | Zynq-7020 Latency | FPGA Frame Rate | Test Top-1 Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AlexNet** | 57.03 M | 0.710 GMAC | **161.28 ms** | **6.20 FPS** | **96.12%** *(0.04% Q15.16 delta from 96.16% FP32)* |
| **ResNet-18** | 11.18 M | 1.824 GMAC | **205.00 ms** | **4.88 FPS** | **90.25%** |
| **VGG-16** | 134.29 M | 15.466 GMAC | **3,216.29 ms** | **0.31 FPS** | **93.35%** |

### AlexNet Per-Class Test Set Recognition (1,384 Crops)

| Vessel Category | Test Crops | Correct | Top-1 Accuracy | Precision | F1-Score |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Container Ship** | 135 | 135 | **100.0%** | 99.2% | 99.6% |
| **Bulk Cargo Carrier** | 293 | 288 | **98.29%** | 98.1% | 98.2% |
| **Ore Carrier** | 330 | 323 | **97.88%** | 97.7% | 97.8% |
| **General Cargo Ship** | 226 | 216 | **95.58%** | 95.2% | 95.4% |
| **Fishing Boat** | 329 | 312 | **94.83%** | 94.8% | 94.8% |
| **Passenger Ship** | 71 | 65 | **91.55%** | 90.9% | 91.2% |
| **Overall Test Suite** | **1,384** | **1,330** | **96.12%** | **96.1%** | **96.12%** |

---

## 4. Zynq-7020 FPGA Hardware Summary & Verified Speedups

Synthesized, placed, and routed in **Vivado 2018.2** targeting **Avnet ZedBoard (`xc7z020clg484-1`)** using signed 32-bit **Q15.16** fixed-point arithmetic:

| Metric | Post-Route System | Notes |
| :--- | :---: | :--- |
| **PL Clock Frequency** | **100.0 MHz** (`clk_fpga_0`) | Timing closed ($WNS = +1.05\text{ ns}$) |
| **DSP48E1 Slices** | **40 / 220 (18.18%)** | 36 in 9-MAC Conv tree + 4 in FC/DMA |
| **Slice LUTs** | **9,891 / 53,200 (18.59%)** | Pipelined streaming architecture |
| **Slice Registers (FF)** | **8,306 / 106,400 (7.81%)** | Balanced register-transfer pipeline |
| **Block RAM (BRAM36)** | **8 tiles / 140 (5.71%)** | Circular dual-port line buffers |
| **Total On-Chip Power** | **1.797 W** | 1.632 W dynamic + 0.139 W static (**45.7 °C** junction) |
| **Compute Throughput / Eff.** | **4.45 GMAC/s (2.48 GMAC/s/W)** | 8.9 GOP/s effective peak compute |

### Hardware Speedup Benchmarks (vs. ARM Cortex-A9 @ 667 MHz)

| Benchmark Scope | FPGA PL Latency (100 MHz) | ARM Cortex-A9 Baseline (667 MHz) | Measured Speedup |
| :--- | :---: | :---: | :---: |
| **Single-Crop Kernel** ($3\times3$ Conv + FC) | **1.70 ms** (`0.78 ms` Conv, 170k cycles) | 18.42 ms (12.28M cycles) | **23.6× FASTER** |
| **Full VGG-16 Network** (End-to-End) | **3,216.29 ms** (321.63M cycles) | 67,280.00 ms (44.85B cycles) | **20.92× FASTER** *(20.9× OLED)* |

Hardware validation captures in [`output/hardware_validation/`](output/hardware_validation/):
- `vivado_post_route_utilization.png` — Vivado post-route utilization & 1.797 W power summary
- `zedboard_oled_vgg16_setup.png` — Physical ZedBoard deployment running VGG-16 (`3216 ms`, `20.9X`, Target: `CARRIER`)
- `zedboard_oled_timing_breakdown.png` — Live OLED readout (`Conv: 1328 ms`, `Total: 3216 ms`, `Speedup: 20.9X`)

---

## 5. PC Software Inference Latency Benchmarks (Batch Size = 1)

Measured in [`ml/Ship_Recognition_FPGA_Acceleration.ipynb`](ml/Ship_Recognition_FPGA_Acceleration.ipynb) (20 warm-up + 100 timed runs on `data_crops/test/bulk_cargo_carrier/000355_crop771.jpg`):

| Model | Execution Device | Median Latency | Mean Latency | Std Dev | Throughput | Predicted Class |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **ResNet-18** | CPU (`Intel64 Family 6`) | 54.825 ms | 68.124 ms | 67.497 ms | 18.24 FPS | Bulk Cargo Carrier |
| **ResNet-18** | NVIDIA GPU (`Quadro P1000`) | **9.021 ms** | 9.752 ms | 2.446 ms | **110.85 FPS** | Bulk Cargo Carrier |
| **VGG16** | CPU (`Intel64 Family 6`) | 298.116 ms | 353.032 ms | 127.405 ms | 3.35 FPS | Bulk Cargo Carrier |
| **VGG16** | NVIDIA GPU (`Quadro P1000`) | **28.431 ms** | 28.549 ms | 0.486 ms | **35.17 FPS** | Bulk Cargo Carrier |

---

## 6. Quick Start

### A. Software Training, Evaluation & Weight Export
```bash
# Ensure Git LFS weights are pulled & install dependencies
git lfs pull
pip install -r requirements.txt

# Generate dataset stats, benchmark CSVs, charts, and HTML dashboards
python ml/run_all.py
python ml/generate_final_report.py

# Export trained PyTorch weights to Q15.16 binary pack + JSON manifest
python sw/quantization/export_weights_q1516.py --model alexnet

# Evaluate a trained checkpoint on the test set (1,384 crops)
python ml/evaluate_and_benchmark.py --model alexnet --checkpoint checkpoints/alexnet_best.pth
```

### B. Standalone Bare-Metal ZedBoard Demo (XSDB / JTAG)
```cmd
cd sw\sdk_app
dump_and_run.bat
```
Open a serial terminal on your UART COM port at **115200 baud** (8-N-1) — see [`sw/sdk_app/README_HOW_TO_RUN.md`](sw/sdk_app/README_HOW_TO_RUN.md) and [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md).

### C. Host Multi-Layer Q15.16 C Runner
```bash
gcc -O2 sw/sdk_app/full_network_runner.c sw/sdk_app/oled_display.c -o full_network_runner
./full_network_runner --self-test
```

### D. FPGA Deployment on ZedBoard (PYNQ Linux)
```bash
cd /home/xilinx/cnn_overlay
sudo python3 cnn_overlay_driver.py
```
