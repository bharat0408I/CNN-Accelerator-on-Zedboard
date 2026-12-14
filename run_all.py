"""
Master execution script for reproducing the results of:
'FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles'
Sensors 2026, 26, 1626.
"""

import os
import pandas as pd
from dataset_distribution import get_class_distribution_table
from hardware_model import calculate_table5_performance, get_table6_vgg16_breakdown
from plot_figure8 import generate_svg, generate_png

def main():
    os.makedirs("output", exist_ok=True)
    print("=" * 80)
    print(" REPRODUCING RESULTS FROM SENSORS 2026 PAPER (Sensors 26, 1626)")
    print("=" * 80)

    # 1. Table 1: Dataset class distribution
    print("\n[1/4] Generating Table 1: SeaShips Dataset Class Distribution...")
    table1 = get_class_distribution_table()
    table1_path = os.path.join("output", "table1_class_distribution.csv")
    table1.to_csv(table1_path, index=False)
    print(table1.to_string(index=False))
    print(f"Saved: {table1_path}")

    # 2. Table 5: Accelerator Performance (Latency, GMAC, FPS)
    print("\n[2/4] Generating Table 5: End-to-End Latency and Throughput...")
    table5 = calculate_table5_performance()
    table5_path = os.path.join("output", "table5_latency_throughput.csv")
    table5.to_csv(table5_path, index=False)
    print(table5.to_string(index=False))
    print(f"Saved: {table5_path}")

    # 3. Table 6: Latency Breakdown for VGG16
    print("\n[3/4] Generating Table 6: Latency Breakdown for VGG16 Inference...")
    table6 = get_table6_vgg16_breakdown()
    table6_path = os.path.join("output", "table6_vgg16_breakdown.csv")
    table6.to_csv(table6_path, index=False)
    print(table6.to_string(index=False))
    print(f"Saved: {table6_path}")

    # 4. Figure 8: Bar chart of FPS and GMAC/image
    print("\n[4/4] Generating Figure 8: End-to-End FPS and GMAC/image plot...")
    svg_path = os.path.join("output", "figure8_end_to_end_fps_gmac.svg")
    png_path = os.path.join("output", "figure8_end_to_end_fps_gmac.png")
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
  <title>Sensors 2026 Reproduction Dashboard</title>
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

    <h2>Table 1. Class distribution of ship instances derived from the SeaShips dataset</h2>
    {table1.to_html(index=False, classes='table')}

    <h2>Table 5. End-to-end latency and throughput of the proposed accelerator</h2>
    {table5.to_html(index=False, classes='table')}

    <h2>Table 6. Latency breakdown for a VGG16 inference</h2>
    {table6.to_html(index=False, classes='table')}

    <h2>Figure 8. End-to-end FPS and GMAC/image for VGG16, AlexNet and ResNet-18</h2>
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

