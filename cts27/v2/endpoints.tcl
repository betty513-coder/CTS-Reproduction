# Named worst path per endpoint at extracted geometry. Only negative paths
# enter the TNS and endpoint diagnostics.
source setup.tcl
set mode $::env(MODE)
set out $dir/$mode
read_db $out/drt.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
read_spef $out/drt.spef
set folder $dir/prefix
file mkdir $folder
foreach k {min max} {
  report_checks -path_delay $k -group_path_count 100000 -endpoint_path_count 1 -slack_max 0 -format end -no_line_splits -digits 8 > $folder/$mode.$k.end
  report_worst_slack -$k -digits 8
  report_tns -$k -digits 8
}
puts END_DONE
