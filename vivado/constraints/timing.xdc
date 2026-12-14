# ==============================================================================
# Timing Constraints: timing.xdc
# Target: Avnet ZedBoard (xc7z020clg484-1) @ 100.0 MHz
# Design: Zynq-7020 CNN Hardware Accelerator System
# Reference: Sensors 2026, 26, 1626 (Section 5)
# ==============================================================================

# Static configuration registers written once by CPU prior to streaming
# (These registers hold constant layer dimensions, bias, and mode during execution)
set_false_path -from [get_cells -hier -quiet -filter {NAME =~ *u_axi_lite/slv_reg* && IS_PRIMITIVE}]
