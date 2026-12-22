# OpenROAD acts only as a neighborhood and feasibility oracle, without ranking.
source v2/common.tcl
set probes 0
set orig [measure]
set zero [safety]
set cur $orig
puts "ROOT [lindex $orig 0] [lindex $zero 0] [lindex $zero 1]"
set f [open $out/edit.tcl w]
for {set it 1} {$it<=12} {incr it} {
  set eligible {}
  foreach b [lsort -unique [concat $paths([lindex $cur 4]) $paths([lindex $cur 5])]] {
    if {[info exists locked($b)]} {continue}
    foreach c {CLKBUF_X2 CLKBUF_X1 BUF_X2 BUF_X1} {
      replace_cell $b $c
      set m [measure]
      if {[lindex $cur 0]-[lindex $m 0]>=0.05 && [lindex $m 1]<[lindex $cur 1] &&
          [lindex $m 2]<=[lindex $orig 2]+1 && [lindex $m 3]<=[lindex $orig 3]+0.5} {
        set stats [safety]
        set why [limits $zero $stats]
        puts "TEST $it $b $c [lindex $m 0] [lindex $stats 0] [lindex $stats 1] $why"
        if {$why eq ""} {
          lappend eligible [list $b $c [lindex $m 0]]
          puts "MOVE $b $c [lindex $m 0]"
        }
      }
    }
    replace_cell $b CLKBUF_X3
  }
  if {abs([lindex $cur 0]-[lindex [measure] 0])>0.005} {error "undo drift"}
  puts "CHOOSE $it"
  flush stdout
  if {[gets stdin k]<0} {error "solver disconnected"}
  if {$k eq "end"} {break}
  if {![string is integer -strict $k] || $k<0 || $k>=[llength $eligible]} {error "invalid choice"}
  lassign [lindex $eligible $k] b c score
  replace_cell $b $c
  set locked($b) 1
  set cur [measure]
  if {abs([lindex $cur 0]-$score)>0.005 || [limits $zero [safety]] ne ""} {error "inconsistent commit"}
  puts $f [list replace_cell $b $c]
}
close $f
check_placement
puts "ANSWER $cur probes $probes"
