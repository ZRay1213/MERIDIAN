"""Regression for the BlackParrot WFI watchdog false-positive patch."""

from __future__ import annotations

import unittest
from pathlib import Path


PATCH = Path(__file__).with_name("evidence") / "blackparrot_watchdog_wait_fix.patch"


def watchdog_increment(*, instret: bool, wfi: bool, waiting: bool) -> int:
    """The patched RTL's stall counter increment as a small executable model."""
    return int((not instret) and (not wfi) and (not waiting))


class BlackParrotWatchdogPatchTest(unittest.TestCase):
    def test_patch_uses_director_wait_state(self) -> None:
        patch = PATCH.read_text(encoding="utf-8")
        self.assertIn("stall_cnt <= stall_cnt + (!instret && !wfi && !waiting);", patch)
        self.assertIn("wire waiting = bp_be_top.director.is_wait;", patch)

    def test_wfi_transition_does_not_accumulate_stall(self) -> None:
        # WFI is a one-cycle commit pulse. The following parked cycles have
        # wfi=0 while director.is_wait remains asserted.
        self.assertEqual(watchdog_increment(instret=False, wfi=True, waiting=True), 0)
        self.assertEqual(watchdog_increment(instret=False, wfi=False, waiting=True), 0)
        self.assertEqual(watchdog_increment(instret=False, wfi=False, waiting=False), 1)


if __name__ == "__main__":
    unittest.main()
