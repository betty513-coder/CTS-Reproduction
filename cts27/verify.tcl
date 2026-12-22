source setup.tcl
set mode $::env(MODE)
set out $dir/$mode
set stage $::env(STAGE)
set start [clock milliseconds]
if {$stage eq "replay"} {
  read_db $dir/ref/drt.odb
} else {
  read_db $dir/cts.odb
}
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
if {$mode ne "ref"} {
  source $out/edit.tcl
  check_placement
}
switch $stage {
  replay {read_spef $dir/ref/drt.spef}
  pre {
    global_route -congestion_iterations 50
    estimate_parasitics -global_routing
  }
}
report_clock_latency -digits 8
report_worst_slack -max -digits 8
report_worst_slack -min -digits 8
report_tns -max -digits 8
report_tns -min -digits 8
foreach type {max_slew max_capacitance} {
  report_check_types -$type -violators -no_line_splits -digits 7 > $out/$stage.$type
}
puts "VERIFY_MS [expr {[clock milliseconds]-$start}]"
