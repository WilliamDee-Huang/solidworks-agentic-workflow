import sys
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from process_guard import ProcessInfo, decide  # noqa: E402


class ProcessGuardTests(unittest.TestCase):
    def test_launch_when_clear(self):
        decision = decide("solidworks", [])
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.action, "launch")

    def test_reuse_one_solidworks(self):
        decision = decide("solidworks", [ProcessInfo(10, "SLDWORKS", 1)])
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.action, "reuse")

    def test_block_multiple_solidworks(self):
        decision = decide(
            "solidworks",
            [ProcessInfo(10, "SLDWORKS", 1), ProcessInfo(11, "SLDWORKS", 1)],
        )
        self.assertFalse(decision.allowed)

    def test_block_cross_tool_overlap(self):
        sw_block = decide("solidworks", [ProcessInfo(12, "Mechanical", 1)])
        ansys_block = decide("ansys", [ProcessInfo(13, "SLDWORKS", 1)])
        self.assertFalse(sw_block.allowed)
        self.assertFalse(ansys_block.allowed)

    def test_block_versioned_ansys_solver(self):
        decision = decide("solidworks", [ProcessInfo(14, "ANSYS221.exe", 1)])
        self.assertFalse(decision.allowed)


if __name__ == "__main__":
    unittest.main()
