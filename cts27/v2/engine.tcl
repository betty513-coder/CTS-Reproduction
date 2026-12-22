# Independent CTS option comparison on the original placed checkpoints.
source setup.tcl
set opt $::env(ENGINE)
set out $dir/$opt
file mkdir $out
read_db $dir/place.odb
read_sdc $dir/place.sdc
settings
estimate_parasitics -placement
repair_clock_inverters
set flags {}
if {$opt eq "useful"} {lappend flags -useful_skew}
clock_tree_synthesis -sink_clustering_enable -repair_clock_nets {*}$flags
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
repair_timing -hold
detailed_placement
check_placement
global_connect
write_db $out/cts.odb
write_sdc $out/cts.sdc
estimate_parasitics -placement
report_clock_latency -digits 8
report_worst_slack -max -digits 8
report_worst_slack -min -digits 8
report_tns -max -digits 8
report_tns -min -digits 8
puts ENGINE_DONE
