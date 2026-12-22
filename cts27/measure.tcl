source setup.tcl
set mode $::env(MODE)
set stage $::env(STAGE)
set out $dir/$mode
file mkdir $out
if {$stage eq "cts"} {
  read_db $dir/cts.odb
} else {
  read_db $out/$stage.odb
}
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
switch $stage {
  cts {estimate_parasitics -placement}
  grt {estimate_parasitics -global_routing}
  drt {read_spef $out/drt.spef}
}
if {$stage eq "drt"} {report_parasitic_annotation -report_unannotated > $out/$stage.annotation}
report_clock_latency -digits 8
report_clock_skew -digits 8
report_clock_skew -hold -digits 8
report_worst_slack -max -digits 8
report_worst_slack -min -digits 8
report_tns -max -digits 8
report_tns -min -digits 8
report_power -digits 7
foreach type {max_slew max_capacitance min_delay max_delay} {
  report_check_types -$type -violators -no_line_splits -digits 7 > $out/$stage.$type
}
set f [open $out/$stage.tsv w]
puts $f "pin\tnet\tps\tx\ty"
set nets [dict create]
foreach pin [all_registers -clock_pins] {
  set inst [get_full_name [$pin instance]]
  set dbinst [[ord::get_db_block] findInst $inst]
  set net [get_full_name [$pin net]]
  dict set nets $net 1
  lassign [$dbinst getLocation] x y
  puts $f "[get_full_name $pin]\t$net\t[expr {1000.0*[get_property $pin arrival_max_rise]}]\t$x\t$y"
}
close $f
set f [open $out/$stage.tree w]
puts $f "buf\tcell\tinput\toutput\tx\ty\tps\tloads"
foreach inst [[ord::get_db_block] getInsts] {
  set cell [[$inst getMaster] getName]
  if {![regexp {^(CLK)?BUF_X[0-9]+$} $cell]} {continue}
  set buf [$inst getName]
  if {![string match "clkbuf_*" $buf]} {continue}
  set ip [[[$inst findITerm A] getNet] getName]
  set op [[$inst findITerm Z] getNet]
  if {$op eq "NULL"} {continue}
  set n [$op getName]
  dict set nets $n 1
  dict set nets $ip 1
  set ps [expr {1000.0*[get_property [get_pins $buf/Z] arrival_max_rise]}]
  lassign [$inst getLocation] x y
  puts $f "$buf\t$cell\t$ip\t$n\t$x\t$y\t$ps\t[expr {[llength [$op getITerms]]-1}]"
}
close $f
if {$stage ne "cts"} {
  set option [expr {$stage eq "grt" ? "-global_route" : "-detailed_route"}]
  report_wire_length -net [dict keys $nets] $option -file $out/$stage.wl
}
puts DONE
