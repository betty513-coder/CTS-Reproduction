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
detailed_route -output_drc $out/drc.rpt -output_guide_coverage $out/coverage.csv -verbose 1
write_db $out/drt.odb
puts "DRT_MS [expr {[clock milliseconds]-$start}]"
define_process_corner -ext_model_index 0 X
set_extraction_rules_file $p/rcx_patterns.rules
extract_parasitics
write_spef $out/drt.spef
puts "RCX_MS [expr {[clock milliseconds]-$start}]"
