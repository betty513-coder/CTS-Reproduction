#!/bin/bash
set -eu
lib=../flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
for n in "$@"; do
 case $n in
   fifo_v3) files="inputs/sv/fifo_v3.sv" ;;
   snitch_serial_divider) files="inputs/sv/cf_math_pkg.sv inputs/sv/lzc.sv inputs/sv/riscv_instr.sv inputs/sv/snitch_serial_divider.sv" ;;
   salsa20) files="inputs/salsa20.v" ;;
 esac
 mkdir -p runs/$n
 ./or yosys -p "read_slang -Iinputs/sv -DCOMMON_CELLS_ASSERTS_OFF --top $n $files; synth -flatten -top $n -noabc; dfflibmap -liberty $lib; abc -liberty $lib; setundef -zero; hilomap -hicell LOGIC1_X1 Z -locell LOGIC0_X1 Z; splitnets; clean; write_verilog -noattr -noexpr -nohex -nodec inputs/${n}_map.v" >runs/$n/synth.log 2>&1 || { tail -10 runs/$n/synth.log; exit 1; }
 ./job place $n
done
