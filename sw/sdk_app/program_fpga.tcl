# ==============================================================================
# Vivado Hardware Manager Bitstream Programming Script for Avnet ZedBoard
# Target: Xilinx Zynq-7020 (xc7z020clg484-1)
# ==============================================================================

set bit_file [file normalize [file join [file dirname [info script]] "cnn_accelerator.bit"]]

puts "=================================================================="
puts ">>> PROGRAMMING ZEDBOARD FPGA WITH CNN ACCELERATOR BITSTREAM <<<"
puts "Bitstream: $bit_file"
puts "=================================================================="

open_hw
connect_hw_server -url localhost:3121
open_hw_target

current_hw_device [get_hw_devices xc7z020_1]
refresh_hw_device -update_hw_probes false [lindex [get_hw_devices xc7z020_1] 0]

set_property PROBES.FILE {} [get_hw_devices xc7z020_1]
set_property FULL_PROBES.FILE {} [get_hw_devices xc7z020_1]
set_property PROGRAM.FILE $bit_file [get_hw_devices xc7z020_1]

puts "Writing bitstream to FPGA fabric..."
program_hw_devices [get_hw_devices xc7z020_1]
refresh_hw_device [lindex [get_hw_devices xc7z020_1] 0]

puts "=================================================================="
puts ">>> PROGRAMMING SUCCESSFUL: CHECK BLUE DONE LED (LD12) IS ON <<<"
puts "=================================================================="

