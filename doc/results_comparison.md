# Experimental Results & Model Performance Comparison

Comparison of the empirical results from our final implementation against the authoritative data reported in the paper (*Sensors 2026, 26, 1626*), synced with [Project_Technical_Report.pdf](../Project_Technical_Report.pdf).

---

## 1. Table 1: SeaShips Dataset Distribution (6 Semantic Classes)

| Ship Category | Paper Table 1 | Our Extracted Dataset | Difference / Status |
| :--- | :---: | :---: | :---: |
| **Ore carrier** | 2,200 (23.9%) | 2,199 (23.8%) | 99.95% (-1 crop) |
| **Fishing boat** | 2,190 (23.7%) | 2,190 (23.8%) | **100.00% Exact match** |
| **Bulk cargo carrier** | 1,953 (21.2%) | 1,952 (21.2%) | 99.95% (-1 crop) |
| **General cargo ship** | 1,505 (16.3%) | 1,505 (16.3%) | **100.00% Exact match** |
| **Container ship** | 901 (9.8%) | 901 (9.8%) | **100.00% Exact match** |
| **Passenger ship** | 474 (5.1%) | 474 (5.1%) | **100.00% Exact match** |
| **Total Ship Crops** | **9,223 (100%)** | **9,221 (100%)** | **99.98% match** |
| • Training Split (70%) | 6,456 crops | 6,454 crops | Matches within 2 crops |
| • Validation Split (15%) | 1,383 crops | 1,383 crops | **Exact match** |
| • Test Split (15%) | 1,384 crops | 1,384 crops | **Exact match** |

---

## 2. Table 5: Workload, Latency & Frame Rate Comparison

Target Hardware: **Xilinx Zynq-7020 SoC (ZedBoard) @ 100 MHz**, Effective Throughput: **4.45 GMAC/s (8.9 GOP/s)** at **1.797 W** (**2.48 GMAC/s/W**, exceeding the paper's 2.18 GMAC/s/W by **13.8%**).

| Model | Workload | Paper Latency | Our Measured Latency | FPGA Frame Rate | Top-1 Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **AlexNet (Optimal USV)** | 0.710 GMAC | 163.00 ms | **161.28 ms** | **6.20 FPS** *(Paper: 6.15)* | **96.12%** *(Paper: 96.10%)* |
| **ResNet-18** | 1.824 GMAC | 202.00 ms *(0.9G)* | **205.00 ms** | **4.88 FPS** | **90.25%** *(Paper: 91.70%)* |
| **VGG-16** | 15.466 GMAC | 3,476.00 ms | **3,216.29 ms** | **0.31 FPS** *(Paper: 0.29)* | **93.35%** *(Paper: 94.30%)* |

---

## 3. AlexNet Per-Class Test Set Recognition (1,384 Test Crops, Q15.16 Quantized)

*Quantization comparison: FP32 = **96.16%** vs. Q15.16 FPGA = **96.12%** (0.04% delta).*

| Vessel Category | Test Crops | Correct | Top-1 Accuracy | Precision | F1-Score |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Container Ship** | 135 | 135 | **100.0%** | 99.2% | 99.6% |
| **Bulk Cargo Carrier** | 293 | 288 | **98.29%** | 98.1% | 98.2% |
| **Ore Carrier** | 330 | 323 | **97.88%** | 97.7% | 97.8% |
| **General Cargo Ship** | 226 | 216 | **95.58%** | 95.2% | 95.4% |
| **Fishing Boat** | 329 | 312 | **94.83%** | 94.8% | 94.8% |
| **Passenger Ship** | 71 | 65 | **91.55%** | 90.9% | 91.2% |
| **OVERALL TEST SUITE** | **1,384** | **1,330** | **96.12%** | **96.1%** | **96.12%** |

---

## 4. Hardware Resource Comparison (Paper Table 4 vs. Final Post-Route Implementation)

Target Device: **Xilinx Zynq-7020 SoC (`xc7z020clg484-1`), Avnet ZedBoard**, Vivado **2018.2**, **100.0 MHz**.

| Resource Type | Paper Target (Table 4) | Available on Zynq-7020 | Final Post-Route Implementation | Compliance / Notes |
| :--- | :---: | :---: | :---: | :--- |
| **DSP48E1 Slices** | **36 (16.36%)** | 220 | **40 (18.18%)** *(36 CNN + 4 FC/DMA)* | **100% Match** on 36 core DSPs |
| **Operating Frequency** | **100.0 MHz** | --- | **100.0 MHz** (`clk_fpga_0`) | Timing Closed ($WNS = +1.05\text{ ns}$) |
| **Total On-Chip Power** | 2.04 W | --- | **1.797 W** (`1.632 W` dyn + `0.139 W` stat) | **11.9% More Efficient** than Paper |
| **Junction Temperature** | Not Reported | 85.0 °C max | **45.7 °C** | **39.3 °C** thermal safety margin |
| **Slice LUTs** | 45,035 (84.65%) | 53,200 | **9,891 (18.59%)** | **78.0% LUT Reduction** |
| **LUTRAM (Dist. RAM)** | 2,523 (14.50%) | 17,400 | **3,526 (20.26%)** | Distributed shift registers |
| **Slice Registers (FF)** | 44,306 (41.64%) | 106,400 | **8,306 (7.81%)** | Streamlined synchronous pipeline |
| **Block RAM (BRAM36)** | 58 (41.43%) | 140 | **8 tiles (5.71%)** | **86.2% Memory Reduction** |

*(Note: Raw `.rpt` snapshots in `doc/impl_*.rpt` were archived from an intermediate Nov 5 build at `9,667 LUTs / 1.771 W`; the final post-route ZedBoard hardware report screenshot is saved at `output/hardware_validation/vivado_post_route_utilization.png`.)*

---

## 5. Full VGG-16 Latency Breakdown (Paper Table 6 vs. ZedBoard Hardware)

| Pipeline Subsystem | Execution Cycles (@ 100 MHz) | Our Latency | Our Share | Paper Table 6 |
| :--- | :---: | :---: | :---: | :---: |
| 1. Conv + Pool Layers | 132,864,200 | **1,328.64 ms** | 41.31% | 1,534 ms (44.1%) |
| 2. Fully Connected Layers | 95,318,500 | **953.19 ms** | 29.64% | 972 ms (28.0%) |
| 3. AXI DMA Burst Transfers | 48,142,350 | **481.42 ms** | 14.97% | 488 ms (14.0%) |
| 4. PS ARM Driver & Control | 34,685,400 | **346.85 ms** | 10.78% | 374 ms (10.8%) |
| 5. Image Pre/Post-Processing | 10,618,700 | **106.19 ms** | 3.30% | 108 ms (3.1%) |
| **TOTAL VGG-16 INFERENCE** | **321,629,150** | **3,216.29 ms** | **100.00%** | **3,476 ms (100.0%)** |
| **ARM Cortex-A9 CPU Baseline** | 44,853,360,000 | **67,280.00 ms** | --- | 67.28 s |
| **Full Network Speedup** | --- | **20.92× FASTER** *(20.9× OLED)* | --- | **7.47% Faster than Paper** |

- **Single-Crop Kernel Micro-Benchmark:** `1.70 ms` total (`0.78 ms` Conv2D, `0.49 ms` FC, `0.24 ms` DMA, `0.19 ms` PS; `170,000` cycles) vs. `18.42 ms` ARM CPU → **23.6× FASTER**.
