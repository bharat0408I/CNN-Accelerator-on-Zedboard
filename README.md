# SeaShips CNN Training, Benchmarking & Zynq-7020 FPGA Hardware Accelerator

End-to-end software training, PC CPU/GPU inference benchmarking, and Xilinx Zynq-7020 FPGA hardware acceleration for embedded maritime ship recognition on Unmanned Surface Vehicles (USVs), reproducing:

> **"FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles"**  
> *Sensors 2026, 26, 1626.* https://doi.org/10.3390/s26051626

---

## 1. Repository Architecture

This unified repository combines **Software CNN Training & Benchmarking** with the **Zynq-7020 Hardware Accelerator (RTL, Vivado, PYNQ & Bare-Metal SDK)**:

```text
.
├── checkpoints/                        # Trained 6-class PyTorch weights (Git LFS: AlexNet, ResNet-18, VGG16)
├── data_crops/                         # Preprocessed 224x224x3 SeaShips crops (train: 6,454 | val: 1,383 | test: 1,384)
├── output/                             # Evaluation CSVs, confusion matrices, Figure 8 plots, dashboards & benchmark screenshots
│
├── models.py                           # PyTorch model builders for VGG16, AlexNet, and ResNet-18 (6 classes)
├── download_dataset.py                 # Downloads SeaShips(7000).zip from HuggingFace
├── prepare_dataset.py                  # Extracts ship bounding boxes into 224x224x3 train/val/test splits
├── dataset_distribution.py             # Generates Table 1 class distribution statistics
├── train.py                            # Fine-tuning script for individual CNN backbones
├── fast_train_all.py                   # Transfer-learning + evaluation pipeline for ResNet-18, AlexNet & VGG16
├── evaluate_and_benchmark.py           # Computes thop MACs/parameters, test accuracy & confusion matrices
├── fixed_point_q1516.py                # Q15.16 fixed-point quantization & DDR traffic model (Section 4.4)
├── hardware_model.py                   # Zynq-7020 analytical latency & throughput model (Tables 5 & 6)
├── plot_figure8.py                     # Generates Figure 8 (FPS vs. GMAC/image) in PNG & SVG
├── run_all.py                          # Reproduces paper tables, Figure 8, and HTML dashboard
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
│   ├── sdk_app/                        # Bare-metal C benchmark suite (Mode 1 CPU vs. Mode 2 FPGA DMA) & XSDB scripts
│   └── scripts/                        # Xilinx SDK automation Tcl scripts
├── vivado/                             # Vivado 2018.2 project, block design Tcl scripts, IP repo & XDC constraints
├── doc/                                # Post-route Vivado reports (utilization, timing, power) & results comparison
├── docs/                               # ZedBoard physical setup & deployment guide
├── ref/                                # Reference HDL/IP blocks
├── MASTER_TECHNICAL_REPORT.md          # Complete hardware micro-architecture & lab troubleshooting guide
├── Project_Technical_Report.pdf        # Project technical report PDF
├── Presentation_Comparative_Analysis.pdf  # Comparative analysis presentation PDF
└── sensors-26-01626.pdf                # Reference paper (Sensors 2026, 26, 1626)
```

---

## 2. Dataset & Model Performance (SeaShips – 6 Classes)

From 7,000 SeaShips coastal surveillance images, **9,221 ship crops** ($224 \times 224 \times 3$) were extracted across 6 maritime categories (`ore_carrier`, `fishing_boat`, `bulk_cargo_carrier`, `general_cargo_ship`, `container_ship`, `passenger_ship`) and split into **Train (6,454 / 70%)**, **Validation (1,383 / 15%)**, and **Test (1,384 / 15%)**.

*(Note: Raw `SeaShips29/` images are excluded from git due to size; run `python download_dataset.py` to fetch the raw archive if needed. All preprocessed `data_crops/` and trained `checkpoints/*.pth` via Git LFS are included.)*

| Model | Parameters | Val Accuracy | Test Top-1 Accuracy | Zynq-7020 Projected Latency | Zynq-7020 Projected FPS |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AlexNet** | 57.03 M | 96.10% | **96.10%** | 160 ms | **6.27 FPS** |
| **VGG16** | 134.29 M | 94.29% | **93.35%** | 3,476 ms | 0.29 FPS |
| **ResNet-18** | 11.18 M | 91.68% | **90.25%** | 205–410 ms | 2.44–4.88 FPS |

---

## 3. PC Software Inference Latency Benchmarks (Batch Size = 1)

Measured in [`Ship_Recognition_FPGA_Acceleration.ipynb`](Ship_Recognition_FPGA_Acceleration.ipynb) (Sections 8 & 9) with **20 warm-up runs** and **100 timed inference-only runs** (CUDA synchronized before/after timing on GPU) using `data_crops/test/bulk_cargo_carrier/000355_crop771.jpg`:

| Model | Execution Device | Median Latency | Mean Latency | Std Dev | Throughput | Predicted Class |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **ResNet-18** | CPU (`Intel64 Family 6`) | 54.825 ms | 68.124 ms | 67.497 ms | 18.24 FPS | Bulk Cargo Carrier |
| **ResNet-18** | NVIDIA GPU (`Quadro P1000`) | **9.021 ms** | 9.752 ms | 2.446 ms | **110.85 FPS** | Bulk Cargo Carrier |
| **VGG16** | CPU (`Intel64 Family 6`) | 298.116 ms | 353.032 ms | 127.405 ms | 3.35 FPS | Bulk Cargo Carrier |
| **VGG16** | NVIDIA GPU (`Quadro P1000`) | **28.431 ms** | 28.549 ms | 0.486 ms | **35.17 FPS** | Bulk Cargo Carrier |

Saved benchmark report screenshots are available in [`output/`](output/):
- `output/Screenshot_1_PC_Software_Benchmark_ResNet18_GPU.png`
- `output/Screenshot_1_PC_Software_Benchmark_VGG16_GPU.png`
- `output/Screenshot_1_PC_Software_Benchmark.png`
- `output/Screenshot_1_PC_Software_Benchmark_VGG16.png`

---

## 4. Zynq-7020 FPGA Hardware Accelerator Summary

Synthesized and implemented in **Vivado 2018.2** targeting **Avnet ZedBoard (`xc7z020clg484-1`)** with signed 32-bit **Q15.16** fixed-point arithmetic:

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **PL Clock Frequency** | **100.0 MHz** (`clk_fpga_0`) | $WNS = +1.051\text{ ns}$ (0 failing endpoints) |
| **DSP48E1 Slices** | **40 / 220 (18.18%)** | Exactly **36 DSPs** in CNN 9-MAC tree + 4 DSPs in DMA |
| **Slice LUTs / FFs** | **9,667 LUTs (18.17%)** / **7,826 FFs (7.36%)** | From [`doc/impl_utilization.rpt`](doc/impl_utilization.rpt) |
| **Total On-Chip Power** | **1.771 W** | 1.632 W dynamic + 0.139 W static ([`doc/impl_power.rpt`](doc/impl_power.rpt)) |
| **Interfaces** | 64-bit AXI HP0 (DMA) + 32-bit AXI GP0 (`0x43C00000`) | Double-buffered burst streaming |
| **Bitstream & Handoff** | [`sw/pynq_driver/cnn_accelerator.bit`](sw/pynq_driver/cnn_accelerator.bit) & `.hwh` | Ready for PYNQ or bare-metal JTAG deployment |

See [`MASTER_TECHNICAL_REPORT.md`](MASTER_TECHNICAL_REPORT.md) and [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md) for module-by-module RTL details, bare-metal SDK instructions, and viva documentation.

---

## 5. Quick Start

### A. Software Training, Evaluation & Notebook Benchmarking
```bash
# Ensure Git LFS weights are pulled
git lfs pull

# Install Python dependencies
pip install torch torchvision numpy pandas matplotlib scikit-learn thop pillow tqdm

# Reproduce analytical tables, Figure 8, and HTML dashboard
python run_all.py

# Evaluate a trained checkpoint on the test set (1,384 crops)
python evaluate_and_benchmark.py --model resnet18 --checkpoint checkpoints/resnet18_best.pth
python evaluate_and_benchmark.py --model vgg16 --checkpoint checkpoints/vgg16_best.pth

# Optional: download raw SeaShips dataset & re-crop
python download_dataset.py
python train.py --model alexnet --epochs 10 --batch_size 64
```

### B. FPGA Deployment on ZedBoard (PYNQ Linux)
```bash
# Copy sw/pynq_driver/ to the ZedBoard SD card (/home/xilinx/cnn_overlay/)
cd /home/xilinx/cnn_overlay
sudo python3 cnn_overlay_driver.py
```

### C. Rebuild Vivado Bitstream & Bare-Metal SDK App
Refer to [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md) and [`vivado/scripts/`](vivado/scripts/) (`build_full_zedboard_system.tcl`, `program_board.tcl`).
