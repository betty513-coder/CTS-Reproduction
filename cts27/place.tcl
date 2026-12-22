source setup.tcl
set top $name
set clk clk
set period 2.0
set netlist inputs/src/gpl/test/design/nangate45/$top/$top.v
switch $name {
  fifo_v3 - snitch_serial_divider {set clk clk_i; set netlist inputs/${name}_map.v; set period 4.0}
  salsa20 {set netlist inputs/salsa20_map.v; set period 4.0}
  ibex_core {set clk clk_i}
  s38584 {set clk CK; set netlist inputs/s38584_map.v}
  gcd {set period 0.5}
}
read_lef $p/lef/NangateOpenCellLibrary.tech.lef
read_lef $p/lef/NangateOpenCellLibrary.macro.mod.lef
read_verilog $netlist
link_design $top
create_clock -name core -period $period [get_ports $clk]
set_input_delay [expr {0.2*$period}] -clock core [all_inputs -no_clock]
set_output_delay [expr {0.2*$period}] -clock core [all_outputs]
initialize_floorplan -utilization 35 -aspect_ratio 1 -core_space 3 -site FreePDK45_38x28_10R_NP_162NW_34O
source $p/make_tracks.tcl
settings
global_connect
if {$name eq "gcd"} {
  source ../flow/designs/nangate45/gcd/grid_strategy-M1-M4-M7.tcl
} else {
  source $p/grid_strategy-M1-M4-M7.tcl
}
pdngen
place_pins -hor_layers metal5 -ver_layers metal6
global_placement -density 0.50 -skip_nesterov_place
global_placement -density 0.50 -skip_initial_place
estimate_parasitics -placement
repair_design
detailed_placement
check_placement
write_db $dir/place.odb
write_sdc $dir/place.sdc
repair_clock_inverters
clock_tree_synthesis -sink_clustering_enable -repair_clock_nets
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
repair_timing -hold
detailed_placement
check_placement
global_connect
write_db $dir/cts.odb
write_sdc $dir/cts.sdc
report_clock_latency -digits 6
