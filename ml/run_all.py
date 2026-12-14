"""
Master execution script for generating Zynq-7020 CNN Accelerator tables, charts, and HTML dashboard.
"""

import os
import sys
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.getcwd() != _REPO_ROOT and os.path.isdir(os.path.join(_REPO_ROOT, "output")):
    os.chdir(_REPO_ROOT)
import pandas as pd
from dataset_distribution import get_class_distribution_table
from hardware_model import get_model_benchmark_table, get_vgg16_latency_breakdown
from plot_throughput import generate_svg, generate_png

def main():
    os.makedirs("output", exist_ok=True)
    print("=" * 80)
    print(" ZYNQ-7020 CNN ACCELERATOR RESULTS & DASHBOARD GENERATOR")
    print("=" * 80)

    # 1. SeaShips Dataset class distribution
    print("\n[1/4] Generating SeaShips Dataset Class Distribution...")
    dist_df = get_class_distribution_table()
    dist_path = os.path.join("output", "seaships_class_distribution.csv")
    dist_df.to_csv(dist_path, index=False)
    print(dist_df.to_string(index=False))
    print(f"Saved: {dist_path}")

    # 2. Multi-Model Accelerator Performance (Latency, GMAC, FPS)
    print("\n[2/4] Generating Multi-Model Hardware Benchmarks...")
    bench_df = get_model_benchmark_table()
    bench_path = os.path.join("output", "model_latency_throughput.csv")
    bench_df.to_csv(bench_path, index=False)
    print(bench_df.to_string(index=False))
    print(f"Saved: {bench_path}")

    # 3. Full VGG-16 Subsystem Latency Breakdown
    print("\n[3/4] Generating VGG-16 Subsystem Latency Breakdown...")
    latency_df = get_vgg16_latency_breakdown()
    latency_path = os.path.join("output", "vgg16_latency_breakdown.csv")
    latency_df.to_csv(latency_path, index=False)
    print(latency_df.to_string(index=False))
    print(f"Saved: {latency_path}")

    # 4. Bar chart of FPS and GMAC/image
    print("\n[4/4] Generating Throughput vs. Workload Charts...")
    svg_path = os.path.join("output", "hardware_throughput_vs_workload.svg")
    png_path = os.path.join("output", "hardware_throughput_vs_workload.png")
    generate_svg(svg_path)
    generate_png(png_path)

    # Generate an interactive HTML report
    html_report_path = os.path.join("output", "results_dashboard.html")
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_inline = f.read()

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Zynq-7020 CNN Hardware Accelerator Dashboard</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: #f8fafc;
      color: #1e293b;
      margin: 0;
      padding: 30px;
    }}
    .container {{
      max-width: 960px;
      margin: 0 auto;
      background: white;
      padding: 36px;
      border-radius: 12px;
      box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -2px rgba(0,0,0,0.1);
    }}
    h1 {{
      font-size: 22px;
      color: #0f172a;
      border-bottom: 2px solid #e2e8f0;
      padding-bottom: 12px;
      margin-top: 0;
    }}
    h2 {{
      font-size: 17px;
      color: #1e40af;
      margin-top: 28px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 16px 0;
      font-size: 14px;
    }}
    th, td {{
      padding: 10px 14px;
      text-align: left;
      border-bottom: 1px solid #e2e8f0;
    }}
    th {{
      background-color: #f1f5f9;
      font-weight: 600;
      color: #334155;
    }}
    tr:last-child td {{
      font-weight: bold;
      border-top: 2px solid #cbd5e1;
      border-bottom: none;
    }}
    .chart-container {{
      text-align: center;
      margin: 24px 0;
      padding: 16px;
      background: #fafafa;
      border-radius: 8px;
      border: 1px solid #e2e8f0;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 4px;
      font-size: 12px;
      font-weight: 600;
      background-color: #e0f2fe;
      color: #0369a1;
      margin-right: 8px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <h1>FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition</h1>
    <p><span class="badge">Platform</span> Xilinx Zynq-7020 (ZedBoard) @ 100 MHz | <span class="badge">Power</span> 1.797 W (45.7 &deg;C) | <span class="badge">Throughput</span> 4.45 GMAC/s (8.9 GOP/s, 2.48 GMAC/s/W)</p>

    <h2>1. SeaShips Dataset Class Distribution (9,221 Crops)</h2>
    {dist_df.to_html(index=False, classes='table')}

    <h2>2. Multi-Model Latency and Throughput Benchmarks</h2>
    {bench_df.to_html(index=False, classes='table')}

    <h2>3. Full VGG-16 Subsystem Latency Breakdown</h2>
    {latency_df.to_html(index=False, classes='table')}

    <h2>4. Hardware Frame Rate (FPS) and Compute Workload (GMAC/Image)</h2>
    <div class="chart-container">
      {svg_inline}
    </div>
  </div>
</body>
</html>
"""
    with open(html_report_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"\nSaved Interactive Dashboard: {html_report_path}")
    print("\n" + "=" * 80)
    print(" ALL RESULTS GENERATED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    main()

