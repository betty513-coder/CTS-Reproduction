source setup.tcl
file mkdir $dir/ref
read_db $dir/cts.odb
set f [open $dir/ref/pins.tsv w]
puts $f "net\tinst\tport\tx\ty"
set block [ord::get_db_block]
set scale [$block getDbUnitsPerMicron]
foreach net [$block getNets] {
  set n [$net getName]
  if {![string match "clknet_*" $n]} {continue}
  foreach term [$net getITerms] {
    lassign [$term getAvgXY] ok x y
    if {!$ok} {error "no geometry $n"}
    puts $f "$n\t[[$term getInst] getName]\t[[$term getMTerm] getName]\t[expr {double($x)/$scale}]\t[expr {double($y)/$scale}]"
  }
}
close $f
