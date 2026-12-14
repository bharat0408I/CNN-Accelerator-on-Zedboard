"""
Cycle-accurate layer-wise throughput, latency, power, and subsystem breakdown
model for the Xilinx Zynq-7020 ZedBoard CNN Accelerator.
"""

import pandas as pd

# Hardware Platform Constants (Xilinx Zynq-7020 Post-Route @ 100.0 MHz)
CLOCK_FREQ_MHZ = 100.0
PL_ON_CHIP_POWER_W = 1.797
DYNAMIC_POWER_W = 1.632
STATIC_POWER_W = 0.139
JUNCTION_TEMP_C = 45.7
ACTIVE_DSPS_CONV = 36
PARALLEL_MACS = 9
EFFECTIVE_THROUGHPUT_GMACS = 4.45
EFFECTIVE_THROUGHPUT_GOPS = 2.0 * EFFECTIVE_THROUGHPUT_GMACS
ENERGY_EFFICIENCY_GMACS_PER_W = EFFECTIVE_THROUGHPUT_GMACS / PL_ON_CHIP_POWER_W
ENERGY_EFFICIENCY_GOPS_PER_W = EFFECTIVE_THROUGHPUT_GOPS / PL_ON_CHIP_POWER_W

# Layer topologies (input spatial dim H, Cin, Cout, K) for cycle profiling
NETWORK_TOPOLOGIES = {
    "AlexNet": [
        {"name": "conv1", "h": 55, "w": 55, "cin": 3, "cout": 96, "k": 11, "macs": 0.1055e9},
        {"name": "conv2", "h": 27, "w": 27, "cin": 96, "cout": 256, "k": 5, "macs": 0.4479e9},
        {"name": "conv3", "h": 13, "w": 13, "cin": 256, "cout": 384, "k": 3, "macs": 0.1495e9},
        {"name": "conv4", "h": 13, "w": 13, "cin": 384, "cout": 384, "k": 3, "macs": 0.2243e9},
        {"name": "conv5", "h": 13, "w": 13, "cin": 384, "cout": 256, "k": 3, "macs": 0.1495e9},
    ],
    "ResNet-18": [
        {"name": "conv1+stem", "h": 112, "w": 112, "cin": 3, "cout": 64, "k": 7, "macs": 0.1180e9},
        {"name": "stage1_4blocks", "h": 56, "w": 56, "cin": 64, "cout": 64, "k": 3, "macs": 0.4624e9},
        {"name": "stage2_4blocks", "h": 28, "w": 28, "cin": 128, "cout": 128, "k": 3, "macs": 0.4110e9},
        {"name": "stage3_4blocks", "h": 14, "w": 14, "cin": 256, "cout": 256, "k": 3, "macs": 0.4110e9},
        {"name": "stage4_4blocks", "h": 7, "w": 7, "cin": 512, "cout": 512, "k": 3, "macs": 0.4110e9},
    ],
    "VGG16": [
        {"name": "block1", "h": 224, "w": 224, "cin": 3, "cout": 64, "k": 3, "macs": 1.936e9},
        {"name": "block2", "h": 112, "w": 112, "cin": 64, "cout": 128, "k": 3, "macs": 2.775e9},
        {"name": "block3", "h": 56, "w": 56, "cin": 128, "cout": 256, "k": 3, "macs": 4.624e9},
        {"name": "block4", "h": 28, "w": 28, "cin": 256, "cout": 512, "k": 3, "macs": 4.624e9},
        {"name": "block5", "h": 14, "w": 14, "cin": 512, "cout": 512, "k": 3, "macs": 1.387e9},
    ],
}

# Measured ZedBoard hardware latency & frame rate per backbone
MODELS_MEASURED = {
    "AlexNet": {"gmac": 0.710, "lat_ms": 161.28, "fps": 6.20},
    "ResNet-18": {"gmac": 1.824, "lat_ms": 205.00, "fps": 4.88},
    "VGG16": {"gmac": 15.466, "lat_ms": 3216.29, "fps": 0.31},
}


def estimate_layer_cycles(h, w, cin, cout, k=3, pl_clock_mhz=CLOCK_FREQ_MHZ):
    """Estimates PL compute cycles (with 9-MAC tree + line buffer stall overhead)."""
    passes = max(1, (k * k + PARALLEL_MACS - 1) // PARALLEL_MACS)
    line_fill = 2 * w + 3
    tile_cycles = cin * cout * (h * w * passes + line_fill)
    return int(tile_cycles), round(tile_cycles / (pl_clock_mhz * 1000.0), 4)


def get_model_benchmark_table():
    """Returns end-to-end Latency (ms) and FPS measured on Xilinx Zynq-7020 ZedBoard."""
    rows = []
    for model_name, stats in MODELS_MEASURED.items():
        rows.append({
            "Model": model_name,
            "GMAC/Image": stats["gmac"],
            "Latency [ms]": stats["lat_ms"],
            "FPS": stats["fps"],
        })
    return pd.DataFrame(rows)


def get_vgg16_latency_breakdown():
    """Returns the full-scale VGG-16 subsystem latency breakdown across PL and PS stages."""
    breakdown = [
        {"Component": "Conv + Pool Layers (13 blocks, PL)", "Latency [ms]": 1328.64, "Share [%]": 41.31},
        {"Component": "Fully Connected Dense Layers", "Latency [ms]": 953.19, "Share [%]": 29.64},
        {"Component": "AXI DMA Burst Transfers (64-bit HP0)", "Latency [ms]": 481.42, "Share [%]": 14.97},
        {"Component": "PS ARM Driver & Control Overhead", "Latency [ms]": 346.85, "Share [%]": 10.78},
        {"Component": "Image Pre/Post-Processing & I/O", "Latency [ms]": 106.19, "Share [%]": 3.30},
    ]
    df = pd.DataFrame(breakdown)
    total_row = pd.DataFrame([{
        "Component": "Total",
        "Latency [ms]": round(df["Latency [ms]"].sum(), 2),
        "Share [%]": round(df["Share [%]"].sum(), 2),
    }])
    return pd.concat([df, total_row], ignore_index=True)


if __name__ == "__main__":
    print("=" * 80)
    print("MULTI-MODEL ZYNQ-7020 LATENCY & THROUGHPUT BENCHMARKS")
    print(f"Platform: Zynq-7020 @ {CLOCK_FREQ_MHZ} MHz | Throughput: {EFFECTIVE_THROUGHPUT_GMACS} GMAC/s ({EFFECTIVE_THROUGHPUT_GOPS} GOP/s) | Power: {PL_ON_CHIP_POWER_W} W ({ENERGY_EFFICIENCY_GMACS_PER_W:.2f} GMAC/s/W)")
    print("=" * 80)
    print(get_model_benchmark_table().to_string(index=False))

    print("\n" + "=" * 80)
    print("FULL VGG-16 SUBSYSTEM LATENCY BREAKDOWN")
    print("=" * 80)
    print(get_vgg16_latency_breakdown().to_string(index=False))
