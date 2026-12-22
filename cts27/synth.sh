#!/bin/bash
set -eu
lib=../flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
./or yosys -p "read_verilog inputs/s38584.v; synth -flatten -top s38584 -noabc; dfflibmap -liberty $lib; abc -liberty $lib; setundef -zero; hilomap -hicell LOGIC1_X1 Z -locell LOGIC0_X1 Z; splitnets; clean; write_verilog -noattr -noexpr -nohex -nodec inputs/s38584_map.v" >runs/synth.log
