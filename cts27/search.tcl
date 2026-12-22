# Explore substitutions on the two extremal paths. Read the fixed SPEF once.
source setup.tcl
set start [clock milliseconds]
set view $::env(VIEW)
set out $dir/$view
if {[info exists ::env(PROFILE)]} {set out $dir/profile/$view}
file mkdir $out
set stage [expr {$view ne "placeopt" ? "grt" : "cts"}]
read_db $dir/cts.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
if {[info exists ::env(PROFILE)]} {
  read_spef $dir/profile/$stage.spef
} else {read_spef $dir/ref/$stage.clock.spef}
set block [ord::get_db_block]
foreach inst [$block getInsts] {
  set n [$inst getName]
  if {![string match clkbuf_* $n]} {continue}
  set child [[$inst findITerm Z] getNet]
  set parent [[$inst findITerm A] getNet]
  set driver([$child getName]) $n
  set source($n) [$parent getName]
  if {[[$inst getMaster] getName] ne "CLKBUF_X3"} {error "unexpected initial drive"}
}
foreach pin [all_registers -clock_pins] {
  set net [get_full_name [$pin net]]
  set path {}
  while {[info exists driver($net)]} {
    lappend path $driver($net)
    set net $source($driver($net))
  }
  if {[llength $path]<2} {error "unmatched sink"}
  set paths([get_full_name $pin]) [lrange $path 0 end-1]
  if {$view eq "leafopt"} {set paths([get_full_name $pin]) [lrange $path 0 0]}
}
proc measure {} {
  global out probes
  incr probes
  report_clock_latency -digits 8 > $out/current.rpt
  set f [open $out/current.rpt]
  set data [read $f]
  close $f
  set match [regexp -all -inline {([0-9.]+) +network latency (\S+)} $data]
  if {[llength $match]!=12} {error "incomplete clock report: $data"}
  lassign $match a lo early a hi late a flo x a fhi y
  set r [expr {1000*($hi-$lo)}]
  set f [expr {1000*($fhi-$flo)}]
  set latency [expr {1000*$hi}]
  set j [expr {$r+0.2*$f+0.1*$latency}]
  return [list $j $r $f $latency $early $late]
}
set probes 0
set f [open $out/edit.tcl w]
set trace [open $out/search.tsv w]
puts $trace "step\tbuf\tcell\tscore\trise_ps\tfall_ps\tlatency_ps\tearly\tlate"
set orig [measure]
set cur $orig
puts $trace "0\tbaseline\t-\t[join $cur \t]"
puts "START $orig"
for {set it 1} {$it<=12} {incr it} {
  set best $cur
  set pick ""
  set candidates [lsort -unique [concat $paths([lindex $cur 4]) $paths([lindex $cur 5])]]
  foreach b $candidates {
    if {[info exists locked($b)]} {continue}
    foreach c {CLKBUF_X2 CLKBUF_X1 BUF_X2 BUF_X1} {
      replace_cell $b $c
      set m [measure]
      if {[lindex $m 0]<[lindex $best 0] && [lindex $m 1]<[lindex $cur 1] &&
          [lindex $m 2]<=[lindex $orig 2]+1 && [lindex $m 3]<=[lindex $orig 3]+0.5} {
        set pick [list $b $c]
        set best $m
      }
    }
    replace_cell $b CLKBUF_X3
  }
  set recovered [measure]
  if {abs([lindex $cur 0]-[lindex $recovered 0])>0.005} {error "RC replay drift: $cur $recovered"}
  if {$pick eq "" || [lindex $cur 0]-[lindex $best 0]<0.05} {break}
  lassign $pick b c
  replace_cell $b $c
  set locked($b) 1
  puts $f [list replace_cell $b $c]
  set cur [measure]
  if {abs([lindex $cur 0]-[lindex $best 0])>0.005} {error "inconsistent edit"}
  puts $trace "$it\t$b\t$c\t[join $cur \t]"
  flush $trace
}
close $trace
close $f
check_placement
puts "FINAL $cur probes $probes"
puts "SEARCH_MS [expr {[clock milliseconds]-$start}]"
