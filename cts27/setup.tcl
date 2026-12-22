set p ../flow/platforms/nangate45
set name $::env(CASE)
set dir runs/$name
file mkdir $dir
read_liberty $p/lib/NangateOpenCellLibrary_typical.lib
set ::env(MIN_CLK_ROUTING_LAYER) metal4
set ::env(MIN_ROUTING_LAYER) metal2
set ::env(MAX_ROUTING_LAYER) metal10
proc settings {} {
  global p
  source $p/setRC.tcl
  source $p/fastroute.tcl
  source $p/global_connect.tcl
}
