source setup.tcl
set mode $::env(MODE)
set out $dir/$mode
file mkdir $out
set start [clock milliseconds]
read_db $dir/cts.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
if {$mode ne "ref"} {
  source $out/edit.tcl
  check_placement
}
global_route -congestion_iterations 50 -verbose
write_db $out/grt.odb
puts "GRT_MS [expr {[clock milliseconds]-$start}]"
