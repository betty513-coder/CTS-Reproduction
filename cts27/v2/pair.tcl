# Optional two-edit fallback when every improving singleton in round 1 failed.
set ::env(VIEW) pair
source v2/common.tcl
set probes 0
set base [measure]
set zero [safety]
set checks [open $out/checks.tsv w]
puts $checks "step\tbuf\tcell\tscore\tsetup_ws\tsetup_tns\thold_ws\thold_tns\tslew\tcap\tdecision"
logcheck 0 baseline - [lindex $base 0] $zero start
set trace [open $out/search.tsv w]
puts $trace "step\tbuf\tcell\tscore\trise_ps\tfall_ps\tlatency_ps\tearly\tlate"
puts $trace "0\tbaseline\t-\t[join $base \t]"
set f [open $out/edit.tcl w]
if {[file size $dir/guard/edit.tcl]>0} {error "singleton accepted"}
set blocked {}
foreach rec [lrange [split [string trim [readfile $dir/guard/checks.tsv]] "\n"] 2 end] {
  lassign [split $rec "\t"] step b c
  if {$step!=1} {error "requires blocked first round"}
  lappend blocked [list $b $c]
}
# A compensating delay at a capture branch can relax the setup penalty.
# Rank leaf drivers by number of distinct negative endpoints among the worst 256.
set counts {}
foreach pin [all_registers -clock_pins] {
  set leaf([get_full_name [$pin instance]]) [lindex $paths([get_full_name $pin]) 0]
}
foreach p [find_timing_paths -path_delay max -group_path_count 256 -endpoint_path_count 1] {
  if {[get_property $p slack]>=0} {continue}
  set ep [get_full_name [get_property $p endpoint]]
  if {[regexp {^(.+)/[^/]+$} $ep all cell] && [info exists leaf($cell)]} {dict incr counts $leaf($cell)}
}
set ordered {}
foreach b [lsort [dict keys $counts]] {lappend ordered [list $b [dict get $counts $b]]}
set top [lrange [lsort -decreasing -integer -index 1 $ordered] 0 5]
puts "CAPTURE $top"
set options {}
foreach move $blocked {
  lassign $move b c
  replace_cell $b $c
  foreach dest $top {
    set u [lindex $dest 0]
    if {$u eq $b} {continue}
    foreach v {CLKBUF_X2 CLKBUF_X1 BUF_X2 BUF_X1} {
      replace_cell $u $v
      set m [measure]
      if {[lindex $base 0]-[lindex $m 0]>=0.05 && [lindex $m 1]<[lindex $base 1] &&
          [lindex $m 2]<=[lindex $base 2]+1 && [lindex $m 3]<=[lindex $base 3]+0.5} {
        lappend options [list [lindex $m 0] $b $c $u $v]
      }
    }
    replace_cell $u CLKBUF_X3
  }
  replace_cell $b CLKBUF_X3
}
set cur [measure]
if {abs([lindex $cur 0]-[lindex $base 0])>0.005} {error "restore failed"}
puts "ELIGIBLE [llength $options]"
foreach op [lsort -real -index 0 $options] {
  lassign $op score b c u v
  replace_cell $b $c
  replace_cell $u $v
  set trial [measure]
  if {abs([lindex $trial 0]-$score)>0.005} {error "pair mismatch"}
  set stats [safety]
  set why [limits $zero $stats]
  if {$why ne ""} {
    logcheck 1 $b,$u $c,$v $score $stats $why
    replace_cell $u CLKBUF_X3
    replace_cell $b CLKBUF_X3
    continue
  }
  logcheck 1 $b,$u $c,$v $score $stats accept
  puts $f [list replace_cell $b $c]
  puts $f [list replace_cell $u $v]
  set cur $trial
  puts $trace "1\t$b,$u\t$c,$v\t[join $cur \t]"
  break
}
close $trace
close $checks
close $f
check_placement
set final [measure]
if {abs([lindex $final 0]-[lindex $cur 0])>0.005 || [limits $zero [safety]] ne ""} {error "final check"}
puts "FINAL $final probes $probes"
puts "SEARCH_MS [expr {[clock milliseconds]-$start}]"
