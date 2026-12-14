set ws "C:/Users/HPPC~1/OneDrive/Desktop/CNN/zynq7020_cnn_accelerator/sw/sdk_app"
setws $ws

if {[file exists [file join $ws "zedboard_hw"]]} {
    puts "Hardware platform zedboard_hw already exists"
} else {
    createhw -name zedboard_hw -hwspec [file join $ws "zedboard_cnn_sys_wrapper.hdf"]
}

if {![file exists [file join $ws "standalone_bsp"]]} {
    createbsp -name standalone_bsp -hwproject zedboard_hw -proc ps7_cortexa9_0 -os standalone
}

if {![file exists [file join $ws "cnn_demo_app"]]} {
    createapp -name cnn_demo_app -hwproject zedboard_hw -proc ps7_cortexa9_0 -os standalone -bsp standalone_bsp -app {Empty Application}
    importsources -name cnn_demo_app -path [file join $ws "main.c"]
    importsources -name cnn_demo_app -path [file join $ws "test_data.h"]
}

projects -build
