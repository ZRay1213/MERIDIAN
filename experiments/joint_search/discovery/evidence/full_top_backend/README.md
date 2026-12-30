# Complete-top backend evidence

This bundle records a headless Ubuntu guest replay of complete RTL tops using OpenROAD-flow-scripts. The goal is to keep complete-core evidence separate from the earlier MERIDIAN ALU and CCE slices.

## Current status

- **Ibex `ibex_core`** completed synthesis, gate STA, placement, CTS, routing, vectorless power, KLayout DRC and LVS on Sky130HD. The final routed design has 160,737 um² standard-cell area, 121.474 MHz reported maximum frequency, -0.232 ns setup WNS, 29.16 mW vectorless power, zero KLayout DRC values and a matching LVS netlist.
- **BlackParrot `bp_multi_top`** completed synthesis, gate STA, placement, CTS, routing and vectorless power on its native Nangate45 configuration with 26 fake RAM macros. KLayout reports 2,197 violations. LVS is blocked because the fake RAM masters have no CDL entries. This result is deliberately marked as Nangate45 and is not a Sky130HD point.
- **Chipyard `SmallBoomV3Config`** generated a full `ChipTop` FIRRTL and split Verilog source, then completed synthesis, gate STA, placement, CTS, global routing, bounded detailed routing and vectorless power on Sky130HD. The backend run uses explicit inferred memory models and large-memory mocking, so it is recorded as a backend connectivity and timing experiment rather than a physical signoff point.

All metrics and status flags are in `full_top_manifest.json`. The copied report files are small, text-based artifacts. Large GDS, DEF, ODB and SPEF files remain in the guest with their original flow paths and are not copied into this repository bundle.

`sta_valid` means that a gate-level STA report was produced. `timing_met` records whether the configured setup constraint was met. This distinction matters for Ibex, whose 8 ns run produced a negative setup WNS while still completing the physical flow.

## Interpretation

The only same-node physical signoff in this bundle is Ibex on Sky130HD. BlackParrot has real full-top physical artifacts, yet its technology and physical checks differ. Chipyard is a generated full top until the gate flow succeeds. No entry claims Linux boot or workload-driven power because no Linux disk image and no VCD/SAIF activity trace were attached to these runs.

- **Chipyard `SmallBoomV3Config` on Sky130HD** now has a complete generated `ChipTop`, a synthesized gate database, placement and global routing, a bounded detailed-route ODB, final DEF/GDS/SPEF and final STA/vectorless power metrics. The backend used explicit inferred memory models and ORFS large-memory mocking because the generated BOOM cache and predictor arrays are too large for the Sky130HD no-macro flow. The final route has 135,560 detailed-route errors and the KLayout DRC process was terminated with error 247 at about 7.8 GB peak memory. The final PSM check also found VDD-to-signal shorts. This is useful full-top backend evidence and a congestion feedback sample. It is not a physical signoff point.

The Chipyard subdirectory includes the final metrics, route report, DRC log, compressed gate netlist, SDC and the two explicit generated adapters used for this experiment.

## Real SRAM bounded replay

`chipyard_smallboom_real_sram_bounded/status.json` records a follow-up replay
of the generated `MeridianSmallBoomV3Sky130Config`. It uses the OpenRAM
`sky130_sram_1rw1r_64x256_8` LEF, Liberty, GDS and CDL views and places 80
macro instances. Yosys mapping passed with a 38,011,010 um² gate-area report,
and the clock constraint was loaded on the generated `clock_uncore` port.

The large behavioral memories outside the adapter were intentionally reduced
to one row with ORFS mocking. PDN previously reached the 7.7 GiB guest limit,
so this replay skipped PDN to reach placement. The guest then stopped
responding during global placement at about 2.7 million placed instances.
Route, post-route STA, DRC, LVS and PSM therefore remain incomplete. This is a
real-macro connectivity and resource-feedback experiment, not a signoff PPA
point. No Linux payload was available in the guest, so boot validity remains
false.
