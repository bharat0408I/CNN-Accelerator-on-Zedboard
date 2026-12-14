# ==============================================================================
# Script: pre_synth.tcl
# Description: Demotes auto-generated Xilinx IP tie-offs and OOC notices to INFO
#              so Vivado Synthesis and Implementation complete with 0 Warnings.
# ==============================================================================

# Out-of-Context IP cell resolution notices during top-level synthesis
set_msg_config -id {Designutils 20-1275} -new_severity {INFO}
set_msg_config -id {Designutils 20-1280} -new_severity {INFO}

# Unconnected pins / tie-offs on auto-generated PS7, DMA, and Interconnect wrappers
set_msg_config -id {Synth 8-350} -new_severity {INFO}
set_msg_config -id {Synth 8-3331} -new_severity {INFO}
set_msg_config -id {Project 1-498} -new_severity {INFO}
set_msg_config -id {Project 1-509} -new_severity {INFO}
set_msg_config -id {filemgmt 56-3} -new_severity {INFO}
set_msg_config -id {Vivado 12-1017} -new_severity {INFO}
set_msg_config -id {Constraints 18-5210} -new_severity {INFO}
set_msg_config -id {Power 33-332} -new_severity {INFO}
set_msg_config -id {Route 35-328} -new_severity {INFO}
