# Chipyard SmallBoom full-top OpenLane attempt

This record covers the generated `ChipTop` source set for `SmallBoomV3Config`.
The source was lowered with firtool options `disallowPackedArrays,disallowLocalVariables` so Yosys can parse the generated RTL. Simulation-only `ClockSourceAtFreqMHz.v` and `Sim*.v` files were excluded from the synthesis source list.

The run used the common MERIDIAN contract on Sky130A

- 2 ns `clock_uncore`
- 0.2 ns input delay
- 1.8 ns output delay
- 40 percent core utilization
- 0.55 placement target density

OpenLane reached Yosys synthesis optimization. At the audit, SSH access was blocked by the host's keyboard-interactive authentication, so no final `metrics.csv`, gate netlist, post-route STA, GDS, DEF or SPEF was available to copy into the repository. The JSON manifest therefore marks all gate, timing and PPA fields false. It is an attempted full-top flow, not a physical result.
