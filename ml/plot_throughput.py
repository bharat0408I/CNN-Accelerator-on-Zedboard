"""
Generates hardware throughput (FPS) vs. workload (GMAC/image) charts for VGG16, AlexNet, and ResNet-18.
Outputs both PNG and SVG visualizations of hardware FPS vs. GMAC/image.
"""

import os
from PIL import Image, ImageDraw, ImageFont

def generate_svg(output_path):
    svg_content = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 500" width="900" height="500" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;">
  <!-- Title / Caption -->
  <text x="450" y="475" text-anchor="middle" font-size="16" font-weight="bold" fill="#1e293b">
    Zynq-7020 End-to-End FPS and GMAC/Image across CNN Architectures
  </text>

  <!-- Plot Area: x: 100 to 820, y: 50 to 380 -->
  <!-- Y-Axis Gridlines and Labels (0 to 17.5 in steps of 2.5) -->
  <!-- Max Y = 17.5 corresponds to y=60, 0 corresponds to y=380. Height = 320. Scale = 320 / 17.5 = 18.2857 px/unit -->
  
  <g stroke="#e2e8f0" stroke-width="1">
    <line x1="80" y1="380" x2="840" y2="380" stroke="#cbd5e1" stroke-width="1.5" />
    <line x1="80" y1="334.3" x2="840" y2="334.3" />
    <line x1="80" y1="288.6" x2="840" y2="288.6" />
    <line x1="80" y1="242.9" x2="840" y2="242.9" />
    <line x1="80" y1="197.1" x2="840" y2="197.1" />
    <line x1="80" y1="151.4" x2="840" y2="151.4" />
    <line x1="80" y1="105.7" x2="840" y2="105.7" />
    <line x1="80" y1="60.0" x2="840" y2="60.0" />
  </g>

  <!-- Y-Axis Labels -->
  <g font-size="11" fill="#64748b" text-anchor="end">
    <text x="70" y="384">0</text>
    <text x="70" y="338">2.5</text>
    <text x="70" y="292">5</text>
    <text x="70" y="247">7.5</text>
    <text x="70" y="201">10</text>
    <text x="70" y="155">12.5</text>
    <text x="70" y="110">15</text>
    <text x="70" y="64">17.5</text>
  </g>

  <!-- Models Separation Lines -->
  <line x1="333" y1="380" x2="333" y2="395" stroke="#cbd5e1" stroke-width="1.5" />
  <line x1="586" y1="380" x2="586" y2="395" stroke="#cbd5e1" stroke-width="1.5" />

  <!-- Model Group 1: VGG16 (Center ~ 207) -->
  <!-- FPS: 0.29 => height = 0.29 * 18.2857 = 5.3 px => y = 374.7 -->
  <!-- GMAC: 15.47 => height = 15.47 * 18.2857 = 282.9 px => y = 97.1 -->
  <rect x="165" y="374.7" width="42" height="5.3" fill="#2b55b2" rx="1" />
  <text x="186" y="367" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">0.31</text>
  
  <rect x="210" y="97.1" width="42" height="282.9" fill="#e65518" rx="1" />
  <text x="231" y="89" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">15.47</text>
  
  <text x="207" y="405" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">VGG16</text>

  <!-- Model Group 2: AlexNet (Center ~ 460) -->
  <!-- FPS: 6.20 => height = 6.20 * 18.2857 = 112.5 px => y = 267.5 -->
  <!-- GMAC: 0.71 => height = 0.71 * 18.2857 = 13.2 px => y = 366.8 -->
  <rect x="418" y="267.5" width="42" height="112.5" fill="#2b55b2" rx="1" />
  <text x="439" y="259" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">6.20</text>
  
  <rect x="463" y="366.8" width="42" height="13.2" fill="#e65518" rx="1" />
  <text x="484" y="359" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">0.71</text>
  
  <text x="460" y="405" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">AlexNet</text>

  <!-- Model Group 3: ResNet-18 (Center ~ 713) -->
  <!-- FPS: 4.88 => height = 4.88 * 18.2857 = 90.3 px => y = 289.7 -->
  <!-- GMAC: 1.820 => height = 1.820 * 18.2857 = 16.5 px => y = 363.5 -->
  <rect x="671" y="289.7" width="42" height="90.3" fill="#2b55b2" rx="1" />
  <text x="692" y="281" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">4.88</text>
  
  <rect x="716" y="363.5" width="42" height="16.5" fill="#e65518" rx="1" />
  <text x="737" y="355" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f172a">1.82</text>
  
  <text x="713" y="405" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">ResNet-18</text>

  <!-- Legend at Bottom -->
  <g transform="translate(360, 435)">
    <rect x="0" y="0" width="16" height="14" fill="#2b55b2" rx="2" />
    <text x="24" y="12" font-size="13" fill="#334155" font-weight="500">FPS</text>
    
    <rect x="80" y="0" width="16" height="14" fill="#e65518" rx="2" />
    <text x="104" y="12" font-size="13" fill="#334155" font-weight="500">GMAC / image</text>
  </g>
</svg>'''
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg_content)
    print(f"SVG chart saved to: {output_path}")

def generate_png(output_path):
    width, height = 1000, 580
    im = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(im)

    # Basic layout parameters
    plot_x0, plot_x1 = 100, 920
    plot_y_bottom = 440
    plot_y_top = 80
    plot_height = plot_y_bottom - plot_y_top
    max_val = 17.5
    scale_y = plot_height / max_val

    # Colors
    color_fps = (43, 85, 178)        # #2b55b2
    color_gmac = (230, 85, 24)       # #e65518
    color_grid = (226, 232, 240)     # Light grey grid
    color_axis = (203, 213, 225)     # Darker grey
    color_text = (30, 41, 59)
    color_subtext = (100, 116, 139)

    # Draw horizontal gridlines (0 to 17.5 in steps of 2.5)
    for val in [0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5]:
        y = plot_y_bottom - val * scale_y
        line_color = color_axis if val == 0 else color_grid
        width_line = 2 if val == 0 else 1
        draw.line([(plot_x0, y), (plot_x1, y)], fill=line_color, width=width_line)
        
        # Label
        lbl = f"{val:g}"
        draw.text((plot_x0 - 35, y - 7), lbl, fill=color_subtext)

    # Models data: (name, fps, gmac, center_x)
    models = [
        ("VGG16", 0.29, 15.47, 240),
        ("AlexNet", 6.20, 0.71, 510),
        ("ResNet-18", 4.88, 1.820, 780),
    ]

    bar_width = 48
    bar_gap = 6

    for name, fps, gmac, cx in models:
        # FPS Bar (left)
        x_fps = cx - bar_width - bar_gap // 2
        h_fps = fps * scale_y
        y_fps = plot_y_bottom - h_fps
        draw.rectangle([x_fps, y_fps, x_fps + bar_width, plot_y_bottom], fill=color_fps)
        
        # FPS Value label
        draw.text((x_fps + 6, y_fps - 18), f"{fps}", fill=color_text)

        # GMAC Bar (right)
        x_gmac = cx + bar_gap // 2
        h_gmac = gmac * scale_y
        y_gmac = plot_y_bottom - h_gmac
        draw.rectangle([x_gmac, y_gmac, x_gmac + bar_width, plot_y_bottom], fill=color_gmac)
        
        # GMAC Value label
        draw.text((x_gmac + 4, y_gmac - 18), f"{gmac:g}", fill=color_text)

        # Model label on x-axis
        draw.text((cx - 24, plot_y_bottom + 12), name, fill=color_text)

    # Dividers between groups
    draw.line([(375, plot_y_bottom), (375, plot_y_bottom + 15)], fill=color_axis, width=2)
    draw.line([(645, plot_y_bottom), (645, plot_y_bottom + 15)], fill=color_axis, width=2)

    # Legend
    leg_y = 500
    draw.rectangle([410, leg_y, 428, leg_y + 14], fill=color_fps)
    draw.text((436, leg_y), "FPS", fill=color_text)

    draw.rectangle([500, leg_y, 518, leg_y + 14], fill=color_gmac)
    draw.text((526, leg_y), "GMAC / image", fill=color_text)

    # Figure Caption
    caption = "Zynq-7020 End-to-End FPS and GMAC/Image across CNN Architectures"
    draw.text((220, 545), caption, fill=color_text)

    im.save(output_path)
    print(f"PNG chart saved to: {output_path}")

if __name__ == "__main__":
    os.makedirs("output", exist_ok=True)
    generate_svg("output/hardware_throughput_vs_workload.svg")
    generate_png("output/hardware_throughput_vs_workload.png")

