# OpenTitan real Ubuntu evidence

This record covers the isolated run on Ubuntu host `smu` under `/home/zhangrui/meridian_linux_runs/opentitan`. The OpenTitan checkout is commit `6e706f4e828c8c701a50da8aa7e0d36c07e33929`. The run used real FuseSoC and Verilator, with Verilator 5.020 unpacked in the user directory.

## Results

| Stage | Status | Exit | Evidence |
| --- | --- | ---: | --- |
| FuseSoC alert_handler lint | completed with warnings | 0 | Generic primitive mapping produced a `.vc` file and Verilator lint. `-Wno-fatal` leaves two upstream width warnings, `WIDTHEXPAND` and `WIDTHTRUNC`. |
| Verilator model generation | generated model | 2 | `Valert_handler.cpp`, headers, object files and `Valert_handler__ALL.a` were generated. FuseSoC's default link failed because the target has no `main`. |
| Reset smoke test | passed | 0 | Custom C++ testbench linked the generated model and printed `alert_handler_reset_smoke intr=0000 esc_tx=85`. |
| Yosys synthesis attempt | blocked | 1 | Yosys 0.33 reached `prim_cipher_pkg.sv:23` and rejected an upstream SystemVerilog package construct. No area or gate count is reported. |

The smoke command was

```text
g++ smoke_tb.cpp verilated.o verilated_threads.o Valert_handler__ALL.a -pthread -latomic -o alert_handler_smoke
./alert_handler_smoke
```

The generated project was built from

```text
uv run fusesoc --cores-root hw run \
  --mapping=lowrisc:prim_generic:all:0.1 \
  --target=default --tool=verilator \
  --build-root=/home/zhangrui/meridian_linux_runs/opentitan/build-alert-default-generic \
  --setup --build lowrisc:earlgrey_ip:alert_handler:0.1
```

## Isolated repairs

The checkout was not presented as an upstream-clean build. Two missing ASAP7 lint files were copied from the generic primitive directory. The Verilator requirement in `hw/tool_requirements.py` was lowered from 5.048 to 5.020 for this isolated run because the host has no root privileges and only 5.020 was available. These edits are recorded in the JSON evidence and should not be treated as OpenTitan changes.

## Boundary of claims

This is a real RTL compile, model generation and reset simulation. It is not a DVSIM result because dvsim 1.52.0 does not register Verilator and VCS is unavailable. It is also not a physical PPA result. No timing, placement, routing, area, power or PPA win is claimed.
