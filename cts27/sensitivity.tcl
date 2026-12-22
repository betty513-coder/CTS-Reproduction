# Batched leaf delay measurements. The clock pin is the common path reference.
source setup.tcl
set work $dir/ref
set start [clock milliseconds]
read_db $::env(INPUT_DB)
read_sdc $dir/cts.sdc
settings
set_propagated_clock [all_clocks]
set stage $::env(STAGE)
proc rc {} {
  global stage work
  switch $stage {
    cts {estimate_parasitics -placement}
    grt {estimate_parasitics -global_routing}
    drt {read_spef $work/drt.spef}
    default {error "Invalid stage"}
  }
}
rc
set leaves [dict create]
set clk_pins [all_registers -clock_pins]
foreach pin $clk_pins {
  set net [get_full_name [$pin net]]
  dict lappend groups $net $pin
}
foreach inst [[ord::get_db_block] getInsts] {
  set buf [$inst getName]
  if {![string match "clkbuf_*" $buf]} {continue}
  set op [[$inst findITerm Z] getNet]
  if {$op eq "NULL" || ![dict exists $groups [$op getName]]} {continue}
  if {[[$inst getMaster] getName] ne "CLKBUF_X3"} {error "Unexpected cell $buf"}
  set n [$op getName]
  dict set leaves $n $buf
  set inpin($n) [get_pins $buf/A]
}
if {[dict size $leaves] != [dict size $groups]} {error "Non-tree sink"}
proc sample {tag} {
  global work leaves inpin groups stage
  report_clock_latency -digits 7
  set fp [open $work/$stage.$tag w]
  puts $fp "net\tbuf\tin_ps\tlo_ps\thi_ps\tn"
  dict for {n buf} $leaves {
    set ip [expr {1000.0*[get_property $inpin($n) arrival_max_rise]}]
    set a {}
    foreach pin [dict get $groups $n] {
      lappend a [expr {1000.0*[get_property $pin arrival_max_rise]}]
    }
    puts $fp "$n\t$buf\t$ip\t[tcl::mathfunc::min {*}$a]\t[tcl::mathfunc::max {*}$a]\t[llength $a]"
  }
  close $fp
}
sample orig
dict for {n buf} $leaves {replace_cell $buf CLKBUF_X2}
rc
sample weak
dict for {n buf} $leaves {replace_cell $buf CLKBUF_X1}
rc
sample weakest
puts "SENS_MS [expr {[clock milliseconds]-$start}]"
