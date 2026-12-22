proc limits {zero trial} {
  set bad {}
  set i 0
  foreach k {setup_ws setup_tns hold_ws hold_tns} {
    set z [lindex $zero $i]
    set v [lindex $trial $i]
    # Use a small absolute floor and a magnitude-scaled tolerance, in ps.
    set tol [expr {max(0.0001,abs($z)*1e-6)}]
    if {$v < min(0.0,$z)-$tol} {lappend bad $k}
    incr i
  }
  foreach k {slew cap} {
    set old [lindex $zero $i]
    dict for {pin slack} [lindex $trial $i] {
      if {![dict exists $old $pin] || $slack < [dict get $old $pin]-0.00001} {
        lappend bad $k
        break
      }
    }
    incr i
  }
  return [join $bad |]
}
