# Explore substitutions on the two extremal paths. Read the fixed SPEF once.
source setup.tcl
set start [clock milliseconds]
set view $::env(VIEW)
set out $dir/$view
file mkdir $out
read_db $dir/cts.odb
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
# Full estimated SPEF retains data path RC for candidate screening.
read_spef $dir/ref/grt.estimate.gz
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
proc readfile {file} {
  set h [open $file r]
  set data [read $h]
  close $h
  return $data
}
proc safety {} {
  global out
  set stats {}
  foreach type {max min} {
    report_worst_slack -$type -digits 8 > $out/ws.rpt
    report_tns -$type -digits 8 > $out/tns.rpt
    foreach part {ws tns} {
      set t [readfile $out/$part.rpt]
      if {![regexp {(?:max|min) +([-0-9.]+)} $t all x]} {error "invalid $part $t"}
      lappend stats [expr {1000*$x}]
    }
  }
  foreach type {max_slew max_capacitance} {
    report_check_types -$type -violators -no_line_splits -digits 7 > $out/$type.rpt
    set bad {}
    foreach row [split [readfile $out/$type.rpt] "\n"] {
      if {![string match "*VIOLATED*" $row]} {continue}
      if {![regexp {^\s*(\S+)\s+\S+\s+\S+\s+([-0-9.]+)\s+\(VIOLATED\)} $row all pin slack]} {
        error "invalid check $row"
      }
      dict set bad $pin $slack
    }
    lappend stats $bad
  }
  return $stats
}
source v2/limits.tcl
proc logcheck {it b c score stats reason} {
  global checks
  puts $checks [join [list $it $b $c $score {*}[lrange $stats 0 3] [dict size [lindex $stats 4]] [dict size [lindex $stats 5]] $reason] "\t"]
  flush $checks
}
