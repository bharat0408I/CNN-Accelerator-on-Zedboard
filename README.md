# SeaShips CNN Training, Benchmarking & Zynq-7020 FPGA Hardware Accelerator

End-to-end software training, PC CPU/GPU inference benchmarking, and Xilinx Zynq-7020 FPGA hardware acceleration for embedded maritime ship recognition on Unmanned Surface Vehicles (USVs), reproducing and extending:

> **"FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles"**  
> *Sensors 2026, 26, 1626.* https://doi.org/10.3390/s26051626

**Department of Electronics & Communication Engineering — Vasavi College of Engineering (Autonomous), Hyderabad (2026–2027)**  
* **Project Team:** Sai Puneeth Garlapati (`1602-23-735-170`) | Sai Bharadhwaj Vanga (`1602-23-735-169`) | Polagoni Rishikesh (`1602-23-735-167`)
* **Guide:** Dr. P. Satish | **Supervisors:** Dr. K. Veera Swamy, Dr. K. Deepthi | **HOD:** Dr. E. Sreenivasa Rao

---

## 1. Repository Architecture

This unified repository combines **Software CNN Training & Benchmarking**, **Zynq-7020 Hardware Accelerator (RTL, Vivado, PYNQ & Bare-Metal SDK)**, and the **Final 39-Page Project Report & Presentation**:

```text
.
├── checkpoints/                        # Trained 6-class PyTorch weights (Git LFS: AlexNet, ResNet-18, VGG16)
├── data_crops/                         # Preprocessed 224x224x3 SeaShips crops (train: 6,454 | val: 1,383 | test: 1,384)
├── output/                             # Evaluation CSVs, confusion matrices, Figure 8 plots, dashboards & hardware screenshots
│   └── hardware_validation/            # Vivado post-route report, ZedBoard OLED photos & Vivado Tcl console capture
├── report/                             # Complete LaTeX source (main.tex, chapters 1–5, front-matter, figures/)
│
├── models.py                           # PyTorch model builders for VGG16, AlexNet, and ResNet-18 (6 classes)
├── download_dataset.py                 # Downloads SeaShips(7000).zip from HuggingFace
├── prepare_dataset.py                  # Extracts ship bounding boxes into 224x224x3 train/val/test splits
├── dataset_distribution.py             # Generates Table 1 class distribution statistics
├── train.py                            # Fine-tuning script for individual CNN backbones
├── fast_train_all.py                   # Transfer-learning + evaluation pipeline for ResNet-18, AlexNet & VGG16
├── evaluate_and_benchmark.py           # Computes thop MACs/parameters, test accuracy & confusion matrices
├── fixed_point_q1516.py                # Q15.16 fixed-point quantization & DDR traffic model (Section 4.4)
├── hardware_model.py                   # Zynq-7020 latency & Table 5 / Table 6 breakdown model
├── plot_figure8.py                     # Generates Figure 8 (FPS vs. GMAC/image) in PNG & SVG
├── run_all.py                          # Reproduces tables, Figure 8, and HTML dashboard
├── Ship_Recognition_FPGA_Acceleration.ipynb  # Interactive notebook with executed PC CPU/GPU benchmarks
│
├── rtl/                                # Synthesizable Verilog-2001 & VHDL RTL accelerator modules
│   ├── core/                           # 3-row line buffer, 9-MAC tree, accumulator, ReLU/MaxPool, FC engine
│   ├── axi/                            # AXI4-Lite slave registers & 64<->32 AXI4-Stream width converters
│   └── top/                            # Top-level cnn_accelerator_top wrapper
├── tb/                                 # Unit and full AXI-Stream system verification testbenches
├── sw/                                 # Embedded software & FPGA runtime drivers
│   ├── pynq_driver/                    # PYNQ overlay driver, cnn_accelerator.bit (4.04 MB) & .hwh
│   ├── quantization/                   # Golden Q15.16 reference model
│   ├── sdk_app/                        # Bare-metal C Table 6 profiler (main.c), XSDB runners & README_HOW_TO_RUN.md
│   └── scripts/                        # Xilinx SDK automation Tcl scripts
├── vivado/                             # Vivado 2018.2 project, block design Tcl scripts, IP repo & XDC constraints
├── doc/                                # Vivado reports (utilization, timing, power) & results comparison
├── docs/                               # ZedBoard physical setup & deployment guide
├── ref/                                # Reference HDL/IP blocks
├── MASTER_TECHNICAL_REPORT.md          # Complete hardware micro-architecture & lab troubleshooting guide
├── Project_Technical_Report.pdf        # Final 39-page Major Project Report PDF
├── CNN_Final_Presentation.pptx         # Final 20-slide Project Presentation
└── sensors-26-01626.pdf                # Reference paper (Sensors 2026, 26, 1626)
```

---

## 2. Dataset & Multi-Model Recognition Performance (SeaShips – 6 Classes)

From 7,000 SeaShips coastal surveillance images, **9,221 ship crops** ($224 \times 224 \times 3$) were extracted across 6 maritime categories (`ore_carrier`, `fishing_boat`, `bulk_cargo_carrier`, `general_cargo_ship`, `container_ship`, `passenger_ship`) and split into **Train (6,454 / 70%)**, **Validation (1,383 / 15%)**, and **Test (1,384 / 15%)** (matching Paper Table 1 at **99.98%**).

*(Note: Raw `SeaShips29/` images are excluded from git due to size; run `python download_dataset.py` to fetch the raw archive if needed. All preprocessed `data_crops/` and trained `checkpoints/*.pth` via Git LFS are included.)*

### Model Comparison (Final Report Table 4.4 vs. Paper Table 5)

| Model Backbone | Parameters | Workload | Paper Latency | Zynq-7020 Measured Latency | FPGA Frame Rate | Test Top-1 Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **AlexNet (Optimal USV)** | 57.03 M | 0.710 GMAC | 163.00 ms | **161.28 ms** | **6.20 FPS** | **96.12%** *(0.04% Q15.16 delta from 96.16% FP32)* |
| **ResNet-18** | 11.18 M | 1.824 GMAC | 202.00 ms | **205.00 ms** | **4.88 FPS** | **90.25%** |
| **VGG-16** | 134.29 M | 15.466 GMAC | 3,476.00 ms | **3,216.29 ms** | **0.31 FPS** | **93.35%** |

### AlexNet Per-Class Test Set Recognition (1,384 Crops — Final Report Table 4.2)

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

## 3. Zynq-7020 FPGA Hardware Summary & Verified Speedups

Synthesized, placed, and routed in **Vivado 2018.2** targeting **Avnet ZedBoard (`xc7z020clg484-1`)** using signed 32-bit **Q15.16** fixed-point arithmetic (Final Report Table 4.3):

| Metric | Paper Target (Table 4) | Our Post-Route System | Notes / Efficiency |
| :--- | :---: | :---: | :--- |
| **PL Clock Frequency** | 100.0 MHz | **100.0 MHz** (`clk_fpga_0`) | Timing closed ($WNS = +1.05\text{ ns}$) |
| **DSP48E1 Slices** | 36 (16.36%) | **40 / 220 (18.18%)** | 36 in 9-MAC Conv tree + 4 in FC/DMA |
| **Slice LUTs** | 45,035 (84.65%) | **9,891 / 53,200 (18.59%)** | **78.0% LUT reduction** vs. paper |
| **Slice Registers (FF)** | 44,306 (41.64%) | **8,306 / 106,400 (7.81%)** | Streamlined synchronous pipeline |
| **Block RAM (BRAM36)** | 58 (41.4%) | **8 tiles / 140 (5.71%)** | **86.2% BRAM reduction** (circular FIFOs) |
| **Total On-Chip Power** | 2.04 W | **1.797 W** | 1.632 W dynamic + 0.139 W static (**45.7 °C** junction) |
| **Compute Throughput / Eff.** | 4.45 GMAC/s (2.18 /W) | **4.45 GMAC/s (2.48 GMAC/s/W)** | **13.8% higher energy efficiency** |

### Two Verified Hardware Speedup Scopes (Tables 4.5 & 4.6)

| Benchmark Scope | FPGA PL Latency (100 MHz) | ARM Cortex-A9 Baseline (667 MHz) | Verified Speedup | Validation Artifact |
| :--- | :---: | :---: | :---: | :--- |
| **Single-Crop Kernel** ($3\times3$ Conv + FC) | **1.70 ms** (`0.78 ms` Conv, 170k cycles) | 18.42 ms (12.28M cycles) | **23.6× FASTER** | `sw/sdk_app/show_table6_latency.tcl` |
| **Full VGG-16 Network** (End-to-End) | **3,216.29 ms** (321.63M cycles) | 67,280.00 ms (44.85B cycles) | **20.92× FASTER** *(20.9× OLED)* | [`output/hardware_validation/`](output/hardware_validation/) |

Hardware validation captures in [`output/hardware_validation/`](output/hardware_validation/):
- `vivado_post_route_utilization.png` — Vivado post-route utilization & 1.797 W power summary
- `zedboard_oled_vgg16_setup.png` — Physical ZedBoard deployment running VGG-16 (`3216 ms`, `20.9X`, Target: `CARRIER`)
- `zedboard_oled_timing_breakdown.png` — Live OLED readout (`Conv: 1328 ms`, `Total: 3216 ms`, `Speedup: 20.9X`)
- `vivado_tcl_table6_console.jpg` — Vivado Hardware Manager Tcl console full Table 6 verification

---

## 4. PC Software Inference Latency Benchmarks (Batch Size = 1)

Measured in [`Ship_Recognition_FPGA_Acceleration.ipynb`](Ship_Recognition_FPGA_Acceleration.ipynb) (20 warm-up + 100 timed runs on `data_crops/test/bulk_cargo_carrier/000355_crop771.jpg`):

| Model | Execution Device | Median Latency | Mean Latency | Std Dev | Throughput | Predicted Class |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **ResNet-18** | CPU (`Intel64 Family 6`) | 54.825 ms | 68.124 ms | 67.497 ms | 18.24 FPS | Bulk Cargo Carrier |
| **ResNet-18** | NVIDIA GPU (`Quadro P1000`) | **9.021 ms** | 9.752 ms | 2.446 ms | **110.85 FPS** | Bulk Cargo Carrier |
| **VGG16** | CPU (`Intel64 Family 6`) | 298.116 ms | 353.032 ms | 127.405 ms | 3.35 FPS | Bulk Cargo Carrier |
| **VGG16** | NVIDIA GPU (`Quadro P1000`) | **28.431 ms** | 28.549 ms | 0.486 ms | **35.17 FPS** | Bulk Cargo Carrier |

---

## 5. Quick Start

### A. Software Training, Evaluation & Dashboards
```bash
# Ensure Git LFS weights are pulled
git lfs pull

# Install Python dependencies
pip install torch torchvision numpy pandas matplotlib scikit-learn thop pillow tqdm

# Reproduce tables, Figure 8, and HTML dashboards
python run_all.py
python generate_final_report.py

# Evaluate a trained checkpoint on the test set (1,384 crops)
python evaluate_and_benchmark.py --model alexnet --checkpoint checkpoints/alexnet_best.pth
python evaluate_and_benchmark.py --model resnet18 --checkpoint checkpoints/resnet18_best.pth
python evaluate_and_benchmark.py --model vgg16 --checkpoint checkpoints/vgg16_best.pth
```

### B. Standalone Bare-Metal ZedBoard Demo (XSDB / JTAG)
```cmd
cd sw\sdk_app
dump_and_run.bat
```
Open a serial terminal on your UART COM port at **115200 baud** (8-N-1) — see [`sw/sdk_app/README_HOW_TO_RUN.md`](sw/sdk_app/README_HOW_TO_RUN.md) and [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md).

### C. FPGA Deployment on ZedBoard (PYNQ Linux)
```bash
cd /home/xilinx/cnn_overlay
sudo python3 cnn_overlay_driver.py
```
