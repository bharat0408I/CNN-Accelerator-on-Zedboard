"""
Hardware analytical throughput, latency, and power model.
Reproduces Table 5, Table 6, and performance equations from:
'FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles'
Sensors 2026, 26, 1626.
"""

import pandas as pd

# Hardware Platform Constants (Xilinx Zynq-7020 @ 100 MHz)
CLOCK_FREQ_MHZ = 100.0
PL_ON_CHIP_POWER_W = 2.04
EFFECTIVE_THROUGHPUT_GMACS = 4.45  # GMAC/s
EFFECTIVE_THROUGHPUT_GOPS = 2.0 * EFFECTIVE_THROUGHPUT_GMACS  # 8.9 GOP/s (1 MAC = 2 OPS)
ENERGY_EFFICIENCY_GOPS_PER_W = EFFECTIVE_THROUGHPUT_GOPS / PL_ON_CHIP_POWER_W  # ~4.36 GOP/s/W

# Benchmark CNN Models Workload (GMAC per 224x224x3 image)
MODELS_WORKLOAD = {
    "VGG16": 15.47,
    "AlexNet": 0.724,
    "ResNet-18": 0.90
}

def calculate_table5_performance():
    """
    Computes Latency (ms) and FPS for each model according to equations (3) & (4):
    Latency (s) = GMAC / Throughput_GMAC_per_s
    FPS = 1.0 / Latency (s)
    """
    results = []
    for model_name, gmac in MODELS_WORKLOAD.items():
        # Latency in seconds and milliseconds
        lat_sec = gmac / EFFECTIVE_THROUGHPUT_GMACS
        lat_ms = round(lat_sec * 1000.0)
        
        # Frame rate in FPS (Effective throughput / GMAC)
        fps = round(EFFECTIVE_THROUGHPUT_GMACS / gmac, 2)
        
        results.append({
            "Model": model_name,
            "GMAC/Image": gmac,
            "Latency [ms]": int(lat_ms),
            "FPS": fps
        })
    
    df = pd.DataFrame(results)
    return df

def get_table6_vgg16_breakdown():
    """
    Returns the latency breakdown for VGG16 on the Zynq-7020 platform.
    """
    breakdown = [
        {"Component": "Conv + Pool (13 blocks, PL)", "Latency [ms]": 1534, "Share [%]": 44.1},
        {"Component": "Fully connected", "Latency [ms]": 972, "Share [%]": 28.0},
        {"Component": "DMA data transfers (AXI HP0, 64-bit)", "Latency [ms]": 488, "Share [%]": 14.0},
        {"Component": "PS control (DMA setup, AXI-Lite, Python)", "Latency [ms]": 374, "Share [%]": 10.8},
        {"Component": "Image I/O and result write-back", "Latency [ms]": 108, "Share [%]": 3.1},
    ]
    df = pd.DataFrame(breakdown)
    total_lat = df["Latency [ms]"].sum()
    total_share = round(df["Share [%]"].sum(), 1)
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
