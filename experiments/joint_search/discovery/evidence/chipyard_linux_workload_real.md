# Chipyard Linux workload evidence

The real `SmallBoomV3Config` Verilator simulator was exercised on Ubuntu 24.04.5.

| Workload | Result | Resource measurement |
| --- | --- | --- |
| RISC-V Sodor `dhrystone.riscv` | Completed with exit 0 and Verilog `$finish` | 46.58 s wall, 24,576 KB peak RSS |
| BlackParrot Buildroot `vmlinux` with normal assertions | Stopped on a real `TLMonitor_61` PutPartial assertion at cycle 416,045,000 | 17.92 s wall, 40,960 KB peak RSS |
| Same `vmlinux` with monitor assertion printing and stop conditions suppressed | Timed out after 60 seconds with no OpenSBI or Linux marker | 60.01 s wall, 34,816 KB peak RSS |

The BlackParrot payload is a valid RISC-V Linux artifact, while its memory protocol does not match the SmallBoom TSI TileLink monitor configuration. The suppressed-monitor run provides a bounded compatibility experiment. It does not establish Linux boot correctness.
