# Chipyard SmallBoom Sky130 adapter

This directory records the generated ChipTop configuration used for the
headless UTM replay. `sky130_sram_macros.sv` tiles the OpenRAM
`sky130_sram_1rw1r_64x256_8` macro for the selected cache and scratchpad
interfaces. The macro has LEF, Liberty, GDS and CDL views in ORFS
`platforms/sky130ram`.

The bounded makefile keeps the full generated SmallBoom top while shrinking
uncovered behavioral memories to one row with ORFS. It is useful for checking
macro connectivity, gate mapping and placement behavior on a 7.7 GiB guest.
It does not represent a full SRAM capacity or a physical signoff point.

The SDC uses the generated `clock_uncore` top port. The PDN script is a
standard-cell core grid chosen to avoid unmatched hierarchical macro grids.
The previous replay reached placement and global placement, then the guest
stopped responding under memory pressure before route, STA and signoff could
finish. That status is recorded in the backend evidence bundle.
