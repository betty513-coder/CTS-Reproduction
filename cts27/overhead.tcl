source setup.tcl
set out $dir/profile
read_db $dir/cts.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
if {$::env(VIEW) eq "routeopt"} {
  global_route -congestion_iterations 50 -verbose
  estimate_parasitics -global_routing -spef_file $out/tmp.spef
} else {
  estimate_parasitics -placement -spef_file $out/tmp.spef
}
