# BlackParrot two-core full-top follow-up

The recorded Ubuntu run built `e_bp_multicore_2_cfg`, passed the tethered smoke test, built a Linux payload, and then stopped with

```text
[BSG-FAIL]: Core 1 stalled for 100000 cycles
```

The watchdog source already exposes `bp_be_top.director.is_wait` as `waiting`, but the stall counter did not use that signal. A parked secondary hart can therefore be counted as stalled after WFI. The patch in `blackparrot_watchdog_wait_fix.patch` adds `!waiting` to the stall-counter condition.

This is a non-synthesizable testbench/watchdog repair. It prevents the false-positive monitor failure, but it does not by itself prove that Core 1 resumed or that Linux boot completed. The patched Linux run and the full `bp_top` Sky130/OpenLane flow remain pending because the Ubuntu host now requires keyboard-interactive MFA. The existing BlackParrot CCE ALU physical result is retained as a derived slice and is not promoted to a full-top result.

The patch was also applied to the pinned upstream source and the complete `bp_tethered` two-core filelist passed Verilator 5.054 `--lint-only` with 578 modules. This verifies syntax and elaboration only. It is not a Linux boot, gate, STA, P&R or PPA result.
