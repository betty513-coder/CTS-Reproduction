source setup.tcl
set d $dir/ref
read_db $d/grt.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
foreach {stage flag} {cts -placement grt -global_routing} {
  estimate_parasitics $flag -spef_file $d/$stage.estimate
  puts "STAGE $stage"
  report_clock_latency -digits 8
}
