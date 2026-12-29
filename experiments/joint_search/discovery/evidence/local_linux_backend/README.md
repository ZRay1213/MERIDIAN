# Local Linux backend replay

This directory records a headless Ubuntu guest replay through the Sky130HD OpenROAD flow. Both slices use the same Liberty, 10 ns clock budget, 35% core utilization target, and 0.40 placement density.

The flow completed Yosys gate mapping, floorplan, tapcell and PDN insertion, placement, CTS, global route, detailed route, RC extraction, final STA, power estimation, final DEF/GDS generation, and KLayout DRC. The final reports are copied beside the final netlist, DEF, GDS, SDC, and SPEF files.

The BlackParrot source is combinational at this slice boundary. Its clock and reset ports are preserved for the physical contract, so its timing number is an input-to-output IO timing proxy. It has no sequential elements and should not be read as a full-core frequency result. The Chipyard source is a SmallBoom-derived ALU semantic slice with a sequential result register.

Neither result represents a full Chipyard top or a two-core BlackParrot Linux system. LVS was not run in this replay. Full-top status is kept explicit in `metrics.json`.

Reproduction from the guest flow directory uses

```sh
make DESIGN_CONFIG=designs/sky130hd/chipyard_smallboom_alu_slice/config.mk
make DESIGN_CONFIG=designs/sky130hd/chipyard_smallboom_alu_slice/config.mk drc
make DESIGN_CONFIG=designs/sky130hd/blackparrot_cce_alu_slice/config.mk
make DESIGN_CONFIG=designs/sky130hd/blackparrot_cce_alu_slice/config.mk drc
```
