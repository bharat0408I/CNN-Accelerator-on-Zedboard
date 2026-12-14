connect
target 2
configparams force-mem-accesses 1

# 1. Unlock SLCR
mwr -force 0xF8000008 0x0000DF0D

# 2. Configure MIO_PIN_07 (0xF800071C): Disable tristate (Bit 0 = 0), LVCMOS 3.3V, GPIO mode
mwr 0xF800071C 0x00000600

# 3. Lock SLCR
mwr -force 0xF8000004 0x0000767B

# 4. Configure GPIO Controller (0xE000A000)
# Bank 0 Direction Register (DIRM_0 at 0xE000A204): Set Bit 7 as Output
mwr 0xE000A204 0x00000080

# Bank 0 Output Enable Register (OEN_0 at 0xE000A208): Enable Bit 7 Output
mwr 0xE000A208 0x00000080

# Bank 0 Output Data Register (DATA_0 at 0xE000A040): Set Bit 7 HIGH
mwr 0xE000A040 0x00000080

puts "SUCCESS: MIO7 (LD9) Pin Mux & Tristate Configured and Set HIGH!"
puts "MIO_PIN_07 = [mrd 0xF800071C]"
puts "DATA_0     = [mrd 0xE000A040]"
exit
