# Reproduction configuration for the bounded SmallBoom backend experiment.
#
# The generated ChipTop is kept complete. The large behavioral memories that
# are not covered by the 64x256x8 macro adapter are intentionally shrunk by
# ORFS for a low-memory replay. This file is a reproducibility record, not a
# signoff configuration.

export DESIGN_NICKNAME = chipyard_smallboom_real_sram_bounded
export DESIGN_NAME = ChipTop
export PLATFORM = sky130hd

export VERILOG_FILES = $(sort $(wildcard $(DESIGN_HOME)/src/chipyard_smallboom_real_sram/*.sv \
    $(DESIGN_HOME)/src/chipyard_smallboom_real_sram/*.v))
export SYNTH_HDL_FRONTEND =
export SDC_FILE = $(DESIGN_HOME)/$(PLATFORM)/chipyard_smallboom_real_sram/constraint.sdc

export CORE_UTILIZATION = 20
export PLACE_DENSITY = 0.30
export PLACE_DENSITY_LB_ADDON = 0.05
export TNS_END_PERCENT = 100
export SETUP_REPAIR_PHASES = PARALLEL_EVAL
export REBUFFER_SIZE_DRIVER = 1
export SWAP_ARITH_OPERATORS = 0
export SYNTH_WRAPPED_OPERATORS = 0
export OPENROAD_HIERARCHICAL = 1

# Real OpenRAM macro views. The path is relative to the ORFS platform tree.
export ADDITIONAL_LEFS = $(PLATFORM_DIR)/../sky130ram/sky130_sram_1rw1r_64x256_8/sky130_sram_1rw1r_64x256_8.lef
export ADDITIONAL_LIBS = $(PLATFORM_DIR)/../sky130ram/sky130_sram_1rw1r_64x256_8/sky130_sram_1rw1r_64x256_8_TT_1p8V_25C.lib
export ADDITIONAL_GDS = $(PLATFORM_DIR)/../sky130ram/sky130_sram_1rw1r_64x256_8/sky130_sram_1rw1r_64x256_8.gds
export ADDITIONAL_CDLS = $(PLATFORM_DIR)/../sky130ram/sky130_sram_1rw1r_64x256_8/sky130_sram_1rw1r_64x256_8.lvs.sp
export GLOBAL_CONNECT_TCL = $(DESIGN_HOME)/$(PLATFORM)/chipyard_smallboom_real_sram/global_connect_real_sram.tcl
export PDN_TCL = $(DESIGN_HOME)/$(PLATFORM)/chipyard_smallboom_real_sram/pdn_real_sram.tcl

# One-row mock is intentional for the low-memory control memories. The SRAM
# adapter itself remains a real LEF/LIB/GDS/CDL macro in this experiment.
export SYNTH_MEMORY_MAX_BITS = 4096
export SYNTH_MOCK_LARGE_MEMORIES = 1
export SYNTH_KEEP_MOCKED_MEMORIES = 1
export NUM_CORES = 1
export ABC_AREA = 1
