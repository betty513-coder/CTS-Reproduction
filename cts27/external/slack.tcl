# Section 3, Punia et al. IJCA 2014 (10.5120/16737-7023), adapted
# sizing preference only. See protocol.md for our ordering choices.
source v2/common.tcl
set probes 0
set f [open $out/edit.tcl w]
set trace [open $out/search.tsv w]
set checks [open $out/checks.tsv w]
puts $checks "step\tbuf\tcell\tscore\tsetup_ws\tsetup_tns\thold_ws\thold_tns\tslew\tcap\tdecision"
puts $trace "step\tbuf\tcell\tscore\trise_ps\tfall_ps\tlatency_ps\tearly\tlate"
set orig [measure]
set zero [safety]
logcheck 0 baseline - [lindex $orig 0] $zero start
set cur $orig
puts $trace "0\tbaseline\t-\t[join $cur \t]"
puts "START $orig"
proc better {stats m best} {
  if {![llength $best]} {return 1}
  lassign $best buf cell prev old
  foreach i {0 1} {
    if {[lindex $stats $i] != [lindex $old $i]} {return [expr {[lindex $stats $i] > [lindex $old $i]}]}
  }
  return [expr {[lindex $m 0]<[lindex $prev 0]}]
}
for {set it 1} {$it<=12} {incr it} {
  set pick {}
  foreach b [lsort -unique [concat $paths([lindex $cur 4]) $paths([lindex $cur 5])]] {
    if {[info exists locked($b)]} {continue}
    foreach c {CLKBUF_X2 CLKBUF_X1 BUF_X2 BUF_X1} {
      replace_cell $b $c
      set m [measure]
      if {[lindex $cur 0]-[lindex $m 0]>=0.05 && [lindex $m 1]<[lindex $cur 1] &&
          [lindex $m 2]<=[lindex $orig 2]+1 && [lindex $m 3]<=[lindex $orig 3]+0.5} {
        set stats [safety]
        set why [limits $zero $stats]
        if {$why eq ""} {
          set why eligible
          if {[better $stats $m $pick]} {set pick [list $b $c $m $stats]}
        }
        logcheck $it $b $c [lindex $m 0] $stats $why
      }
    }
    replace_cell $b CLKBUF_X3
  }
  if {abs([lindex $cur 0]-[lindex [measure] 0])>0.005} {error "RC drift"}
  if {![llength $pick]} {break}
  lassign $pick b c m stats
  replace_cell $b $c
  set cur [measure]
  if {abs([lindex $cur 0]-[lindex $m 0])>0.005 || [limits $zero [safety]] ne ""} {error "inconsistent commit"}
  set locked($b) 1
  puts $f [list replace_cell $b $c]
  puts $trace "$it\t$b\t$c\t[join $cur \t]"
}
close $trace
close $checks
close $f
check_placement
puts "FINAL $cur probes $probes"
puts "SEARCH_MS [expr {[clock milliseconds]-$start}]"
