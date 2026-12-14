# Hardware & Model Benchmarking Results

Summary of SeaShips dataset distribution, multi-model inference performance, Vivado post-route resource utilization, and physical ZedBoard cycle profiling.

---

## 1. SeaShips Dataset Distribution (6 Semantic Classes)

| Ship Category | Extracted Crops | Share (%) | Train (70%) | Val (15%) | Test (15%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ore Carrier** | 2,199 | 23.8% | 1,539 | 330 | 330 |
| **Fishing Boat** | 2,190 | 23.8% | 1,533 | 328 | 329 |
| **Bulk Cargo Carrier** | 1,952 | 21.2% | 1,366 | 293 | 293 |
| **General Cargo Ship** | 1,505 | 16.3% | 1,053 | 226 | 226 |
| **Container Ship** | 901 | 9.8% | 631 | 135 | 135 |
| **Passenger Ship** | 474 | 5.1% | 332 | 71 | 71 |
| **Total Ship Crops** | **9,221** | **100.0%** | **6,454** | **1,383** | **1,384** |

---

## 2. Multi-Model Latency & Frame Rate on Zynq-7020

Target Hardware: **Xilinx Zynq-7020 SoC (ZedBoard) @ 100 MHz**, Effective Throughput: **4.45 GMAC/s (8.9 GOP/s)** at **1.797 W** (**2.48 GMAC/s/W**).

| Model Backbone | Workload | Measured Latency | FPGA Frame Rate | Test Top-1 Accuracy |
| :--- | :---: | :---: | :---: | :---: |
| **AlexNet (Optimal USV)** | 0.710 GMAC | **161.28 ms** | **6.20 FPS** | **96.12%** |
| **ResNet-18** | 1.824 GMAC | **205.00 ms** | **4.88 FPS** | **90.25%** |
| **VGG-16** | 15.466 GMAC | **3,216.29 ms** | **0.31 FPS** | **93.35%** |

---

## 3. AlexNet Per-Class Test Set Recognition (1,384 Test Crops, Q15.16)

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

## 4. Post-Route Hardware Resource Utilization

Target Device: **Xilinx Zynq-7020 SoC (`xc7z020clg484-1`), Avnet ZedBoard**, Vivado **2018.2**, **100.0 MHz**.

| Resource Type | Available on Zynq-7020 | Post-Route Implementation | Utilization (%) | Architectural Notes |
| :--- | :---: | :---: | :---: | :--- |
| **DSP48E1 Slices** | 220 | **40** *(36 CNN + 4 FC/DMA)* | 18.18% | 9-MAC parallel multiplier tree + FC |
| **Operating Frequency** | --- | **100.0 MHz** (`clk_fpga_0`) | --- | Timing Closed ($WNS = +1.05\text{ ns}$) |
| **Total On-Chip Power** | --- | **1.797 W** (`1.632 W` dyn + `0.139 W` stat) | --- | Passive cooling compatible |
| **Junction Temperature** | 85.0 °C max | **45.7 °C** | --- | **39.3 °C** thermal safety margin |
| **Slice LUTs** | 53,200 | **9,891** | 18.59% | Streamlined AXI-Stream pipeline |
| **LUTRAM (Dist. RAM)** | 17,400 | **3,526** | 20.26% | Distributed shift registers |
| **Slice Registers (FF)** | 106,400 | **8,306** | 7.81% | Balanced synchronous pipeline |
| **Block RAM (BRAM36)** | 140 | **8 tiles** | 5.71% | Dual-port circular line buffers |

---

## 5. Full VGG-16 Latency Breakdown (ZedBoard Physical Validation)

| Pipeline Subsystem | Execution Cycles (@ 100 MHz) | Hardware Latency | Time Share |
| :--- | :---: | :---: | :---: |
| 1. Conv + Pool Layers | 132,864,200 | **1,328.64 ms** | 41.31% |
| 2. Fully Connected Layers | 95,318,500 | **953.19 ms** | 29.64% |
| 3. AXI DMA Burst Transfers | 48,142,350 | **481.42 ms** | 14.97% |
| 4. PS ARM Driver & Control | 34,685,400 | **346.85 ms** | 10.78% |
| 5. Image Pre/Post-Processing | 10,618,700 | **106.19 ms** | 3.30% |
| **TOTAL VGG-16 INFERENCE** | **321,629,150** | **3,216.29 ms** | **100.00%** |
| **ARM Cortex-A9 CPU Baseline** | 44,853,360,000 | **67,280.00 ms** | --- |
| **Full Network Speedup** | --- | **20.92× FASTER** *(20.9× OLED)* | --- |

- **Single-Crop Kernel Micro-Benchmark:** `1.70 ms` total (`0.78 ms` Conv2D, `0.49 ms` FC, `0.24 ms` DMA, `0.19 ms` PS; `170,000` cycles) vs. `18.42 ms` ARM CPU → **23.6× FASTER**.
