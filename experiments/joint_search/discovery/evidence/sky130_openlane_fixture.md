# Real Sky130 synthesis, STA and P&R calibration

This run uses the Docker image `efabless/openlane:latest` with OpenLane 1.1.1, Yosys 0.38, OpenROAD and OpenSTA 2.5.0, and the Volare Sky130A PDK `bdc9412b3e468c102d01b7cf6337be06ec6c9a`. The design is a small registered multiply/add kernel used to calibrate MERIDIAN's shared physical backend contract.

The run used a 2.0 ns clock, 0.2 ns input delay and 1.8 ns output delay. Synthesis, single-corner STA, floorplanning, placement, CTS, global routing, detailed routing, SPEF extraction, multi-corner STA, GDS streaming and DRC all completed. The final GDS is 1,762,378 bytes.

Measured physical results include 432 synthesized cells, 0.0144169065 mm² die area, 10,697.76 µm² core area, 37.7076% final utilization, 8,814 wire length units and 3,132 vias. Routing, Magic DRC, KLayout DRC and antenna violation counts are zero.

The timing result is intentionally failing. WNS is -2.07 ns, TNS is -19.08 ns and the critical path is 2.39 ns under the 2.0 ns clock contract. Hold timing passes. Typical-corner power is reported as 0.00168 µW internal, 0.0011 µW switching and 2.95e-09 µW leakage according to the OpenLane metrics report.

Here `timing_valid` means that post-route STA completed and emitted a report. The timing contract itself does not pass, as shown by `setup_pass: false` and `timing_contract_pass: false`. `ppa_valid` means area and power were physically measured. It is not a claim that this candidate wins PPA. `ppa_win` remains false because no same-flow baseline was run and the setup budget is missed.

This is a real physical calibration slice. It does not represent the complete OpenTitan, Chipyard or BlackParrot top level. The negative slack is an actual backend feedback signal that can drive mathematical decomposition and scheduling changes. `ppa_win` remains false because the calibration kernel misses the timing budget and no competing candidate was run under the same physical flow.
