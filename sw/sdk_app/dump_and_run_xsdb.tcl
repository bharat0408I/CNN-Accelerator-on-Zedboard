# ==============================================================================
# XSDB (Xilinx System Debugger) Automated FPGA Dump & Execution Script
# Target: Avnet ZedBoard Zynq-7020 (ARM Cortex-A9 #0 + FPGA PL)
# ==============================================================================

set script_dir [file normalize [file dirname [info script]]]
set bit_file   [file join $script_dir "cnn_accelerator.bit"]
set ps7_init   [file join $script_dir "ps7_init.tcl"]
set elf_file   [file join $script_dir "cnn_demo_app.elf"]

puts "=================================================================="
puts ">>> 1. CONNECTING TO HARDWARE SERVER (JTAG) <<<"
puts "=================================================================="
connect
after 1000

puts "Targeting ARM Cortex-A9 Core 0..."
targets -set -nocase -filter {name =~ "ARM*#0"}
rst -system
after 1000

puts "=================================================================="
puts ">>> 2. DUMPING BITSTREAM ONTO FPGA FABRIC (PL) <<<"
puts "Bitstream: $bit_file"
puts "=================================================================="
fpga -file $bit_file
after 1000
puts ">>> FPGA PL Fabric Programmed! (Blue DONE LED LD12 is ON) <<<"

puts "=================================================================="
puts ">>> 3. INITIALIZING ZYNQ PROCESSING SYSTEM (PS & DDR3) <<<"
puts "=================================================================="
source $ps7_init
ps7_init
ps7_post_config
after 500

puts "=================================================================="
puts ">>> 4. DOWNLOADING APPLICATION ELF TO ARM CORTEX-A9 <<<"
puts "ELF File: $elf_file"
puts "=================================================================="
if {[file exists $elf_file]} {
    dow $elf_file
    after 500
    puts "=================================================================="
    puts ">>> 5. EXECUTING BENCHMARK ON HARDWARE <<<"
    puts ">>> Open your Serial Terminal (COM18 / 115200 baud) for live output <<<"
    puts "=================================================================="
    con
} else {
    puts "Note: cnn_demo_app.elf not found in standalone_app folder."
    puts "Compile main.c in SDK or run build_sdk.tcl first to generate the ELF."
}

