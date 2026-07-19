from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from run_workflow import REPOSITORY_ROOT, run_python_script, snapshot_sources  # noqa: E402


class RunWorkflowTests(unittest.TestCase):
    def test_snapshot_sources_records_copy_on_write_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original = root / "source" / "fixture.SLDPRT"
            original.parent.mkdir()
            original.write_bytes(b"native-cad-placeholder")
            run_dir = root / "run"
            (run_dir / "source_snapshot").mkdir(parents=True)

            copied = snapshot_sources(
                {"source": {"originals": [str(original)]}}, run_dir
            )

            snapshot = run_dir / "source_snapshot" / original.name
            self.assertEqual(len(copied), 1)
            self.assertEqual(
                Path(copied[0]["original"]).resolve(), original.resolve()
            )
            self.assertEqual(
                Path(copied[0]["snapshot"]).resolve(), snapshot.resolve()
            )
            self.assertEqual(snapshot.read_bytes(), original.read_bytes())
            self.assertEqual(
                json.loads((run_dir / "source_map.json").read_text(encoding="utf-8")),
                copied,
            )

    def test_cad_script_receives_portable_runtime_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = Path(temp_dir) / "run"
            (run_dir / "logs").mkdir(parents=True)
            source_map = run_dir / "source_map.json"
            source_map.write_text("[]\n", encoding="utf-8")
            job_snapshot = run_dir / "cad_job.snapshot.yaml"
            job_snapshot.write_text("schema_version: 1\n", encoding="utf-8")
            probe = Path(temp_dir) / "probe.py"
            probe.write_text(
                "import json, os\n"
                "from pathlib import Path\n"
                "payload = {key: os.environ[key] for key in (\n"
                "    'CAD_RUN_DIR', 'CAD_JOB_PATH', 'CAD_SOURCE_MAP_PATH',\n"
                "    'SOLIDWORKS_AGENTIC_WORKFLOW_ROOT')}\n"
                "(Path(os.environ['CAD_RUN_DIR']) / 'runtime_env.json').write_text(\n"
                "    json.dumps(payload), encoding='utf-8')\n",
                encoding="utf-8",
            )

            run_python_script(probe, run_dir, job_snapshot)

            payload = json.loads(
                (run_dir / "runtime_env.json").read_text(encoding="utf-8")
            )
            self.assertEqual(payload["CAD_RUN_DIR"], str(run_dir))
            self.assertEqual(payload["CAD_JOB_PATH"], str(job_snapshot))
            self.assertEqual(payload["CAD_SOURCE_MAP_PATH"], str(source_map))
            self.assertEqual(
                payload["SOLIDWORKS_AGENTIC_WORKFLOW_ROOT"], str(REPOSITORY_ROOT)
            )


if __name__ == "__main__":
    unittest.main()
