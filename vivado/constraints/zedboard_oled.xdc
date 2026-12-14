# ==============================================================================
# Digilent / Avnet ZedBoard On-Board 128x32 OLED Display Constraints (Bank 13)
# ==============================================================================
set_property PACKAGE_PIN AB12 [get_ports {oled_sclk}] ;# Serial Clock Input
set_property PACKAGE_PIN AA12 [get_ports {oled_sdin}] ;# Serial Data Input
set_property PACKAGE_PIN U10  [get_ports {oled_dc}]   ;# Data / Command Control
set_property PACKAGE_PIN U9   [get_ports {oled_res}]  ;# Active-low Reset
set_property PACKAGE_PIN U11  [get_ports {oled_vbat}] ;# VBAT Power Control
set_property PACKAGE_PIN U12  [get_ports {oled_vdd}]  ;# VDD Logic Power Control

set_property IOSTANDARD LVCMOS33 [get_ports {oled_sclk}]
set_property IOSTANDARD LVCMOS33 [get_ports {oled_sdin}]
set_property IOSTANDARD LVCMOS33 [get_ports {oled_dc}]
set_property IOSTANDARD LVCMOS33 [get_ports {oled_res}]
set_property IOSTANDARD LVCMOS33 [get_ports {oled_vbat}]
set_property IOSTANDARD LVCMOS33 [get_ports {oled_vdd}]
