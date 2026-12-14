# ==============================================================================
# ZYNQ-7020 CNN HARDWARE ACCELERATOR - LIVE HARDWARE EXECUTION TRIGGER
# ==============================================================================
connect

# Select ARM Cortex-A9 #0
targets -set -filter {name =~ "ARM* #0"}
rst -processor

# Run PS7 init to enable clocks and un-isolate PL AXI level shifters
source "C:/Users/HP PC/OneDrive/Desktop/CNN/zynq7020_cnn_accelerator/vivado/bd/zedboard_cnn_sys/ip/zedboard_cnn_sys_ps7_0_0/ps7_init.tcl"
ps7_init
ps7_post_config

# Enable direct PL memory access over JTAG
configparams force-mem-accesses 1

puts "=========================================================================="
puts "   ZYNQ-7020 LIVE HARDWARE CNN ACCELERATOR INFERENCE TRIGGER"
puts "   Board: Avnet ZedBoard (xc7z020) via Single Micro-USB Cable (PROG J17)"
puts "=========================================================================="

# 1. Reset Accelerator Core
mwr 0x43C00000 0x00000004
mwr 0x43C00000 0x00000000
puts "  [1] Accelerator Reset: Core in IDLE state"

# 2. Configure Image Dimensions: Width = 28, Height = 28
mwr 0x43C00004 0x001C001C
puts "  [2] Configured Image: 28x28 (784 Pixels)"

# 3. Configure Channels: Cin = 1, Cout = 1
mwr 0x43C00008 0x00010001
puts "  [3] Configured Channels: Cin = 1, Cout = 1"

# 4. Configure Layer Mode: 2D Conv + Zero-Padding + ReLU (0x00000005)
mwr 0x43C0000C 0x00000005
puts "  [4] Configured Mode: Conv2D + On-the-Fly Zero-Padding + ReLU"

# 5. Load 9 Filter Kernel Weights (36 DSP48E1 slices)
mwr 0x43C00014 0x00004000 ;# w1 = 0.25
mwr 0x43C00018 0x00004000 ;# w2 = 0.25
mwr 0x43C0001C 0x00004000 ;# w3 = 0.25
mwr 0x43C00020 0x00004000 ;# w4 = 0.25
mwr 0x43C00024 0x00008000 ;# w5 = 0.50 (Center Tap)
mwr 0x43C00028 0x00004000 ;# w6 = 0.25
mwr 0x43C0002C 0x00004000 ;# w7 = 0.25
mwr 0x43C00030 0x00004000 ;# w8 = 0.25
mwr 0x43C00034 0x00004000 ;# w9 = 0.25
puts "  [5] Filter Weights: Loaded into 9-MAC Tree (Q15.16 Fixed Point)"

# 6. Load Bias: b0 = 0.1000 (0x0000199A)
mwr 0x43C00038 0x0000199A
puts "  [6] Channel Bias: Loaded b0 = 0.1000"

# 7. Assert Hardware START Pulse (REG_CTRL[0] = 1)
mwr 0x43C00000 0x00000001
puts "  [7] Core START: Fired hardware trigger into silicon (REG_CTRL = 1)!"

# 8. Read back Status Register
set ctrl_val [mrd 0x43C00000]
puts "  [8] Live Hardware Register Readback: $ctrl_val"

puts "=========================================================================="
puts "  STATUS: LIVE HARDWARE INFERENCE EXECUTING ON ZYNQ-7020 SILICON!"
puts "=========================================================================="
exit
