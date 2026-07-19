import copy
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from job_contract import canonical_fingerprint, load_job, prepare_run, validate_job  # noqa: E402


class JobContractTests(unittest.TestCase):
    def setUp(self):
        self.example = load_job(SKILL_ROOT / "examples" / "cad_job.example.yaml")

    def test_example_is_valid(self):
        self.assertEqual(validate_job(self.example), [])

    def test_fingerprint_is_stable(self):
        clone = copy.deepcopy(self.example)
        clone["_contract_path"] = "another-machine"
        self.assertEqual(canonical_fingerprint(self.example), canonical_fingerprint(clone))

    def test_null_parameter_requires_unknown_status(self):
        clone = copy.deepcopy(self.example)
        clone["parameters"][-1]["status"] = "assumed"
        self.assertTrue(any("null value" in issue for issue in validate_job(clone)))

    def test_hard_lock_cannot_be_null(self):
        clone = copy.deepcopy(self.example)
        clone["geometry"]["hard_locks"][0]["value"] = None
        self.assertTrue(any("cannot be null" in issue for issue in validate_job(clone)))

    def test_prepare_run_creates_ledger(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = prepare_run(self.example, temp_dir)
            self.assertTrue((run_dir / "cad_job.snapshot.yaml").is_file())
            self.assertTrue((run_dir / "state.json").is_file())
            self.assertTrue((run_dir / "events.jsonl").is_file())
            self.assertTrue((run_dir / "quarantine").is_dir())


if __name__ == "__main__":
    unittest.main()
