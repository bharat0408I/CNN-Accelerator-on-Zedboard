"""
Generates the comprehensive final HTML report combining:
1. SeaShips Dataset Class Distribution (9,221 crops)
2. Multi-Model Accuracy & Hardware Benchmarks
3. Throughput vs. Workload Chart
4. Per-class Precision, Recall, and F1 metrics for all 3 models.
"""

import os
import sys
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.getcwd() != _REPO_ROOT and os.path.isdir(os.path.join(_REPO_ROOT, "output")):
    os.chdir(_REPO_ROOT)
import pandas as pd

def build_final_dashboard():
    t1_path = "output/seaships_class_distribution.csv"
    res_path = "output/all_models_final_results.csv"
    svg_path = "output/hardware_throughput_vs_workload.svg"

    t1_df = pd.read_csv(t1_path) if os.path.exists(t1_path) else pd.DataFrame()
    res_df = pd.read_csv(res_path) if os.path.exists(res_path) else pd.DataFrame()
    
    svg_content = ""
    if os.path.exists(svg_path):
        with open(svg_path, "r", encoding="utf-8") as f:
            svg_content = f.read()

    # Per-class reports
    reports_html = ""
    for m in ["resnet18", "alexnet", "vgg16"]:
        rep_p = f"output/{m}_classification_report.csv"
        if os.path.exists(rep_p):
            r_df = pd.read_csv(rep_p, index_col=0)
            reports_html += f"<h3>{m.upper()} Per-Class Classification Report</h3>"
            reports_html += r_df.to_html(classes="table", float_format="%.3f")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Final CNN Ship Recognition & FPGA Hardware Results</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: #f8fafc;
      color: #0f172a;
      padding: 30px;
    }}
    .container {{
      max-width: 1000px;
      margin: 0 auto;
      background: #ffffff;
      padding: 40px;
      border-radius: 12px;
      box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);
    }}
    h1 {{ font-size: 24px; color: #1e3a8a; border-bottom: 2px solid #e2e8f0; padding-bottom: 12px; }}
    h2 {{ font-size: 18px; color: #2563eb; margin-top: 32px; }}
    h3 {{ font-size: 15px; color: #475569; margin-top: 20px; }}
    table {{ width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }}
    th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
    th {{ background: #f1f5f9; font-weight: 600; color: #334155; }}
    tr:last-child td {{ font-weight: bold; border-top: 2px solid #cbd5e1; }}
    .chart {{ text-align: center; background: #fafafa; padding: 20px; border: 1px solid #e2e8f0; border-radius: 8px; margin: 20px 0; }}
    .badge {{ background: #dbeafe; color: #1e40af; padding: 4px 8px; border-radius: 4px; font-weight: 600; font-size: 12px; margin-right: 8px; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>FPGA-Based CNN Acceleration & Ship Recognition Pipeline</h1>
    <p>
      <span class="badge">Hardware Target</span> Zynq-7020 (ZedBoard) @ 100 MHz |
      <span class="badge">Throughput</span> 4.45 GMAC/s (8.9 GOP/s) |
      <span class="badge">Power</span> 1.797 W (2.48 GMAC/s/W, 45.7 &deg;C)
    </p>

    <h2>1. SeaShips Dataset Class Distribution (9,221 Crops)</h2>
    {t1_df.to_html(index=False, classes='table') if not t1_df.empty else '<p>Pending...</p>'}

    <h2>2. Multi-Model Hardware &amp; Recognition Benchmarks (1,384 Test Crops)</h2>
    {res_df.to_html(index=False, classes='table') if not res_df.empty else '<p>Pending...</p>'}

    <h2>3. Hardware Throughput (FPS) vs. Workload (GMAC/Image)</h2>
    <div class="chart">
      {svg_content}
    </div>

    <h2>4. Detailed Per-Class Recognition Metrics</h2>
    {reports_html}
  </div>
</body>
</html>
"""
    out_file = "output/final_comprehensive_dashboard.html"
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Generated dashboard: {out_file}")

if __name__ == "__main__":
    build_final_dashboard()

