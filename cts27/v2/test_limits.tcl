source v2/limits.tcl
proc must {obs expected} {
  if {$obs ne $expected} {error "expected $expected, received $obs"}
}
set s {30 0 10 0 {} {}}
must [limits $s {0 0 0 0 {} {}}] {}
must [limits $s {-1 -5 -2 -10 {} {}}] setup_ws|setup_tns|hold_ws|hold_tns
set f {-500 -400000 8 0 {a -0.55} {p -3.0}}
must [limits $f {-500.0001 -400000.30 2 0 {} {}}] {}
must [limits $f {-501 -400001 2 0 {a -0.56} {p -3.1}}] setup_ws|setup_tns|slew|cap
must [limits $f {-490 -300000 3 0 {b -0.1} {q -0.1}}] slew|cap
must [limits $f {-490 -300000 3 0 {a -0.4} {p -2.9}}] {}
must [limits $f {-490 -300000 3 0 {} {p -3.000001}}] {}
puts "PASS: 7 synthetic guard tests"
