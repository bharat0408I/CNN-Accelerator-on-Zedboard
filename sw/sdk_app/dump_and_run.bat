@echo off
REM ==============================================================================
REM One-Click ZedBoard FPGA Program & Benchmark Execution Launcher
REM ==============================================================================

echo ==================================================================
echo    AVNET ZEDBOARD (ZYNQ-7020) CNN ACCELERATOR DUMP & RUN SCRIPT
echo ==================================================================
echo Checking Xilinx SDK / XSDB environment...

where xsdb >nul 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] xsdb not found in standard system PATH.
    echo Trying default Vivado/SDK 2018.2 / 2018.3 paths...
    if exist "C:\Xilinx\SDK\2018.2\bin\xsdb.bat" set PATH=C:\Xilinx\SDK\2018.2\bin;%PATH%
    if exist "C:\Xilinx\SDK\2018.3\bin\xsdb.bat" set PATH=C:\Xilinx\SDK\2018.3\bin;%PATH%
    if exist "C:\Xilinx\Vivado\2018.2\bin\xsdb.bat" set PATH=C:\Xilinx\Vivado\2018.2\bin;%PATH%
    if exist "C:\Xilinx\Vivado\2018.3\bin\xsdb.bat" set PATH=C:\Xilinx\Vivado\2018.3\bin;%PATH%
)

echo.
echo Please ensure:
echo   1. ZedBoard 12V power adapter is connected to J20 and SW8 is ON.
echo   2. Micro-USB Cable 1 is connected to J17 (PROG) for JTAG.
echo   3. Micro-USB Cable 2 is connected to J14 (UART) for Serial Terminal.
echo   4. Boot jumpers JP7-JP11 are set to GND (bottom / 0 position).
echo.
echo Make sure your Serial Terminal (PuTTY / Tera Term) is OPEN on COM18 @ 115200 baud!
echo.
pause

echo.
echo Running XSDB to program FPGA bitstream and launch benchmark...
call xsdb "%~dp0dump_and_run_xsdb.tcl"

if %errorlevel% neq 0 (
    echo.
    echo [NOTE] If XSDB could not connect directly, you can program via Vivado:
    echo        vivado -mode batch -source "%~dp0program_fpga.tcl"
    echo        Then run cnn_demo_app from Xilinx SDK.
)

echo.
pause

