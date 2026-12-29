# BlackParrot Ubuntu Linux boot evidence

Host `smu` is Ubuntu 24.04.5 on Linux 6.8.0-149-generic. The actual two-core RTL target was built with Verilator 5.020 using `CFG=e_bp_multicore_2_cfg`.

## Linux image

Buildroot produced a RISC-V Linux `vmlinux`. The isolated SDK command below then produced the OpenSBI payload and `linux-2.riscv`.

```text
make linux.riscv OPENSBI_NCPUS=2 MEM_SIZE=64 \
  BR2_PRIMARY_SITE=https://sources.buildroot.net \
  PLATFORM_RISCV_ISA=rv64imafdc_zicsr_zifencei \
  PLATFORM_RISCV_ABI=lp64d
```

The upstream `bp-linux` Makefile asks for `PLATFORM=generic/blackparrot`, while the pinned upstream OpenSBI submodule has no such platform directory. For this isolated experiment, the OpenSBI fork branch `black-parrot/opensbi:multicore` was checked out and the local Makefile path was changed to `PLATFORM=blackparrot`. That workaround generated the payload and is recorded as a source/toolchain repair. It is not an upstream MERIDIAN change.

## Tethered Verilator boot attempts

```text
timeout 240s make -C bp_top/verilator \
  CFG=e_bp_multicore_2_cfg SUITE=linux PROG=linux-2 \
  MAX_CYCLE_P=2000000 MAX_INSTR_P=1000000 sim.verilator
```

The process returned zero because the Makefile's log checker does not propagate the `[BSG-FAIL]` marker. The semantic result is a failed boot. It ran for 47.48 seconds, used 116736 KB peak RSS, and stopped with `Core 1 stalled for 100000 cycles`.

A one-core control run reached `OpenSBI v0.7`, `Platform Name: BlackParrot`, and `Test payload running`, then stopped with `Core 00000000 stalled for 100000 cycles`. It also reported `Platform HART Count: 2` despite the one-core image request. This is evidence that firmware entry was reached. It is not a Linux boot pass.

## Claim boundary

`linux_image_built=true` and `boot_pass=false`. No Linux userspace marker was observed. No gate-level, timing, placement, routing, power, or physical PPA result is claimed. Full hashes and timings are in [`blackparrot_2core_ubuntu_real.json`](blackparrot_2core_ubuntu_real.json).

## Stall diagnosis and pending repair

The upstream watchdog already snoops `bp_be_top.director.is_wait` through a
`waiting` wire, but the original counter ignores it and increments whenever
`!instret && !wfi`. A WFI instruction only asserts `wfi` for its commit cycle.
The following parked cycles can therefore be counted as a stall even though
the hart is intentionally waiting for an interrupt. This matches the observed
sequence in both runs, where OpenSBI and the test payload were reached before
the watchdog fired. The proposed instrumentation-only patch is recorded in
[`blackparrot_watchdog_wait_fix.patch`](blackparrot_watchdog_wait_fix.patch).

This is a diagnosis and a reproducible patch candidate. It is not marked as a
fixed Linux boot until a fresh two-core Verilator run with the patched watchdog
observes a completion marker and no `[BSG-FAIL]`.

The patched source was later elaborated against the complete `bp_tethered` two-core filelist with Verilator 5.054. The lint-only run passed for 578 modules. This checks syntax and elaboration of the patch. It does not replace the required Ubuntu Verilator 5.020 Linux rerun.
