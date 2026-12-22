# Measure timing at every prefix of the unconstrained R trajectory.
# Also replay G and the optional pair in a fresh STA state.
source v2/common.tcl
set probes 0
set m0 [measure]
set zero [safety]
set checks [open $out/checks.tsv w]
puts $checks "step\tbuf\tcell\tscore\tsetup_ws\tsetup_tns\thold_ws\thold_tns\tslew\tcap\tdecision"
logcheck 0 baseline - [lindex $m0 0] $zero start
set trace [open $out/skew.tsv w]
puts $trace "step\tmethod\trise_ps\tfall_ps\tmax_ps"
puts $trace "0\tref\t[join [lrange $m0 1 3] \t]"
foreach mode {routeopt guard pair} {
  if {![file exists $dir/$mode/edit.tcl]} {continue}
  set used {}
  set step 0
  foreach line [split [string trim [readfile $dir/$mode/edit.tcl]] "\n"] {
    lassign $line cmd b c
    if {$cmd ne "replace_cell"} {error "bad edit $line"}
    replace_cell $b $c
    lappend used $b
    incr step
    set m [measure]
    set check [safety]
    set why [limits $zero $check]
    if {$why eq ""} {set why pass}
    logcheck $mode.$step $b $c [lindex $m 0] $check $why
    puts $trace "$step\t$mode\t[join [lrange $m 1 3] \t]"
  }
  foreach b [lreverse $used] {replace_cell $b CLKBUF_X3}
  if {abs([lindex [measure] 0]-[lindex $m0 0])>0.005} {error "drift on restore"}
}
close $trace
close $checks
puts "PREFIX_DONE"
