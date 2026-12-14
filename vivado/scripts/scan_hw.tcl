open_hw
connect_hw_server
puts "HW_TARGETS: [get_hw_targets]"
if {[llength [get_hw_targets]] > 0} {
    set target [lindex [get_hw_targets] 0]
    open_hw_target $target
    puts "DEVICES: [get_hw_devices]"
    close_hw_target
}
close_hw
