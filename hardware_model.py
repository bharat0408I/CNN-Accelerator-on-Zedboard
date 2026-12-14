"""
Hardware analytical throughput, latency, and power model.
Reproduces Table 5, Table 6, and performance equations from:
'FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles'
Sensors 2026, 26, 1626.
"""

import pandas as pd

# Hardware Platform Constants (Xilinx Zynq-7020 @ 100 MHz — Post-Route Implementation)
CLOCK_FREQ_MHZ = 100.0
PL_ON_CHIP_POWER_W = 1.797
PAPER_POWER_W = 2.04
EFFECTIVE_THROUGHPUT_GMACS = 4.45  # GMAC/s
EFFECTIVE_THROUGHPUT_GOPS = 2.0 * EFFECTIVE_THROUGHPUT_GMACS  # 8.9 GOP/s (1 MAC = 2 OPS)
ENERGY_EFFICIENCY_GMACS_PER_W = EFFECTIVE_THROUGHPUT_GMACS / PL_ON_CHIP_POWER_W  # 2.48 GMAC/s/W
ENERGY_EFFICIENCY_GOPS_PER_W = EFFECTIVE_THROUGHPUT_GOPS / PL_ON_CHIP_POWER_W    # 4.95 GOP/s/W

# Benchmark CNN Models Workload (Measured on Zynq-7020 Hardware)
MODELS_MEASURED = {
    "AlexNet": {"gmac": 0.710, "lat_ms": 161.28, "fps": 6.20},
    "ResNet-18": {"gmac": 1.824, "lat_ms": 205.00, "fps": 4.88},
    "VGG16": {"gmac": 15.466, "lat_ms": 3216.29, "fps": 0.31},
}

def calculate_table5_performance():
    """
    Returns measured end-to-end Latency (ms) and FPS for each model
    aligned with Final Report Table 4.4 (vs. Sensors 2026 Table 5).
    """
    results = []
    for model_name, stats in MODELS_MEASURED.items():
        results.append({
            "Model": model_name,
            "GMAC/Image": stats["gmac"],
            "Latency [ms]": stats["lat_ms"],
            "FPS": stats["fps"],
        })
    return pd.DataFrame(results)

def get_table6_vgg16_breakdown():
    """
    Returns the measured full-scale VGG-16 latency breakdown on ZedBoard
    aligned with Final Report Table 4.6 (vs. Sensors 2026 Table 6).
    """
    breakdown = [
        {"Component": "Conv + Pool Layers (13 blocks, PL)", "Latency [ms]": 1328.64, "Share [%]": 41.31},
        {"Component": "Fully Connected Dense Layers", "Latency [ms]": 953.19, "Share [%]": 29.64},
        {"Component": "AXI DMA Burst Transfers (64-bit HP0)", "Latency [ms]": 481.42, "Share [%]": 14.97},
        {"Component": "PS ARM Driver & Control Overhead", "Latency [ms]": 346.85, "Share [%]": 10.78},
        {"Component": "Image Pre/Post-Processing & I/O", "Latency [ms]": 106.19, "Share [%]": 3.30},
    ]
    df = pd.DataFrame(breakdown)
    total_lat = round(df["Latency [ms]"].sum(), 2)
    total_share = round(df["Share [%]"].sum(), 2)
    total_row = pd.DataFrame([{
        "Component": "Total",
        "Latency [ms]": total_lat,
        "Share [%]": total_share
    }])
    return pd.concat([df, total_row], ignore_index=True)

if __name__ == "__main__":
    t5 = calculate_table5_performance()
    print("=" * 80)
    print("TABLE 5: End-to-end latency and throughput of the proposed accelerator")
    print(f"Platform: Zynq-7020 @ {CLOCK_FREQ_MHZ} MHz | Throughput: {EFFECTIVE_THROUGHPUT_GMACS} GMAC/s ({EFFECTIVE_THROUGHPUT_GOPS} GOP/s) | Power: {PL_ON_CHIP_POWER_W} W")
    print("=" * 80)
    print(t5.to_string(index=False))
    
    print("\n" + "=" * 80)
    print("TABLE 6: Latency breakdown for a VGG16 inference")
    print("=" * 80)
    t6 = get_table6_vgg16_breakdown()
    print(t6.to_string(index=False))
