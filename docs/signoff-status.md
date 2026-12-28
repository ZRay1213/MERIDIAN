# MERIDIAN signoff status

Revision `165cdc652de8114158ad1a75e279afb7394382f4`. Overall status is **blocked**.

This page is generated from archived evidence. Missing artifacts are kept as blockers.

| Stage | Status | Evidence | Blockers |
|---|---|---|---|
| spec | **passed** | `phys/examples/mixed.json`<br>`phys/discover.py`<br>`phys/frontend.py` | — |
| rtl_functional | **passed** | `results/ibex_compare/summary.json`<br>`results/ibex_repair/summary.json`<br>`verify.py` | — |
| formal | **passed** | `results/meridian_audit/lean.log`<br>`results/meridian_audit/relations.csv`<br>`experiments/joint_search/discovery/test_bitvector.py`<br>`experiments/joint_search/discovery/test_seq_equiv.py` | — |
| synthesis | **passed** | `results/ibex_compare/summary.json`<br>`results/openlayout/metrics.json` | — |
| sta_single_corner | **passed** | `results/ibex_compare/summary.json`<br>`results/openlayout/metrics.json` | — |
| pvt_sta | **missing** | `docs/reproduction.md` | Run setup and hold at the project-defined PVT corners with versioned libraries and SDC. |
| pdn_ir_em | **blocked** | `results/ibex_compare/summary.json`<br>`docs/reproduction.md` | Add vector-based and vectorless IR-drop plus EM reports with current extraction and activity. |
| drc | **partial** | `results/ibex_compare/summary.json`<br>`results/openlayout/metrics.json`<br>`verify_openlayout.py` | Close all reported GDS rules under the declared rule deck before calling whole-chip signoff. |
| lvs | **passed** | `results/ibex_compare/summary.json`<br>`native/lvs.py` | — |
| antenna | **partial** | `results/ibex_compare/summary.json`<br>`docs/openlayout.md` | Resolve antenna markers under the same final rule deck and re-run extraction and LVS. |
| gate_level_sdf | **partial** | `results/ibex_compare/summary.json`<br>`verify.py` | Add an SDF-annotated gate replay with timing checks and the exact SPEF/SDF hash. |
| dft | **missing** | — | Define scan architecture, insert scan, run ATPG and archive stuck-at and transition coverage. |
| package_io | **missing** | — | Select the IO and package stack and add pad, ESD, power-integrity and package constraints. |
| tapeout | **blocked** | `README.md`<br>`docs/reproduction.md`<br>`assets.lock.json` | Complete the blocked stages, freeze sources and tools, run final checks, and produce a signed release manifest. |

## Interpretation

The repository demonstrates a reproducible research flow from workload and contract through RTL, mapped gates, post-route extraction, timing, power estimation and connectivity checks.
Whole-chip physical signoff remains open because the archived runs retain electrical violations and antenna markers, and the repository has no multi-corner STA, IR-drop, EM, DFT or package evidence.

## Regeneration

```bash
python3 verify.py
python3 verify_openlayout.py
python3 tools/signoff_audit.py
```
