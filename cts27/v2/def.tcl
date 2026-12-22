source setup.tcl
set d $dir/$::env(ENGINE)
read_db $d/cts.odb
write_def $d/state.def
