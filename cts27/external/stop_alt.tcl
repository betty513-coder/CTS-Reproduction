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
for {set it 1} {$it<=12} {incr it} {
  set options {}
  set candidates [lsort -unique [concat $paths([lindex $cur 4]) $paths([lindex $cur 5])]]
  foreach b $candidates {
    if {[info exists locked($b)]} {continue}
    foreach c {CLKBUF_X2 CLKBUF_X1 BUF_X2 BUF_X1} {
      replace_cell $b $c
      set m [measure]
      if {[lindex $cur 0]-[lindex $m 0]>=0.05 && [lindex $m 1]<[lindex $cur 1] &&
          [lindex $m 2]<=[lindex $orig 2]+1 && [lindex $m 3]<=[lindex $orig 3]+0.5} {
        lappend options [list [lindex $m 0] $b $c]
      }
    }
    replace_cell $b CLKBUF_X3
  }
  set recovered [measure]
  if {abs([lindex $cur 0]-[lindex $recovered 0])>0.005} {error "RC replay drift: $cur $recovered"}
  # Lazy constrained argmin. A lower-ranked proposal need not be screened
  # after the first feasible proposal in stable cost order.
  set commit 0
  foreach option [lsort -real -index 0 [lreverse $options]] {
    lassign $option score b c
    replace_cell $b $c
    set trial [measure]
    if {abs([lindex $trial 0]-$score)>0.005} {error "inconsistent edit"}
    set stats [safety]
    set why [limits $zero $stats]
    if {$view ne "fullrc" && $why ne ""} {
      logcheck $it $b $c $score $stats $why
      replace_cell $b CLKBUF_X3
      if {$view eq "stop_alt"} {break}
      continue
    }
    logcheck $it $b $c $score $stats accept
    set locked($b) 1
    puts $f [list replace_cell $b $c]
    set cur $trial
    puts $trace "$it\t$b\t$c\t[join $cur \t]"
    flush $trace
    set commit 1
    break
  }
  if {!$commit} {break}
}
close $trace
close $checks
close $f
check_placement
set final [measure]
if {abs([lindex $final 0]-[lindex $cur 0])>0.005} {error "final clock mismatch"}
set failures [limits $zero [safety]]
if {$view ne "fullrc" && $failures ne ""} {error "final screen failed $failures"}
puts "FINAL $final probes $probes"
puts "SEARCH_MS [expr {[clock milliseconds]-$start}]"
