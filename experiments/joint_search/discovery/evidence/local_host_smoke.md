# Local host RTL smoke

This record is a host-side smoke run. It does not promote any slice to gate-valid, STA-valid, P&R-valid, or PPA-valid.

| slice | Verilator | simulation | Yosys |
|---|---|---|---|
| Chipyard SmallBoom ALU | PASS | PASS | PASS |
| BlackParrot CCE ALU | PASS | not run because no testbench | PASS |
| OpenTitan `prim_count` | PASS | FAIL on set check | PASS |

The OpenTitan simulation failure is retained as a regression signal. The testbench observed `cnt_o=255` after a committed set to 5.

The host has Yosys and Verilator. OpenROAD and KLayout are absent, and the Docker daemon is unavailable. UTM guest-agent access is also unavailable, so real Linux gate, STA, P&R, and PPA remain pending.
