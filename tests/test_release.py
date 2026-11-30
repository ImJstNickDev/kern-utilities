from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "scripts/package_release.py"


class PublisherContract(unittest.TestCase):
    def test_arbitrary_or_missing_tag_cannot_produce_an_archive(self):
        with tempfile.TemporaryDirectory() as dest:
            for tag in ("main", "hello/v1.0.0+local", "../hello/v1.0.0", "hello/v9999.0.0"):
                proc = subprocess.run(["python3", PACK, tag, "--output-dir", dest], capture_output=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertNotIn(b"can't open file", proc.stderr)
                self.assertEqual(list(Path(dest).iterdir()), [])

    def test_pack_matches_published_identity_and_refuses_overwrite(self):
        binary = os.environ.get("KERN_TEST_BIN")
        if not binary:
            self.skipTest("set KERN_TEST_BIN to a pinned Kern executable")
        import hashlib
        import json
        import tomllib
        index = tomllib.loads((ROOT / "index/hello.toml").read_text())
        release = next(r for r in index["releases"] if r["version"] == "1.1.0")
        expected = release["artifacts"][0]
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)
            command = ["python3", PACK, release["tag"], "--output-dir", dest, "--kern", binary]
            proc = subprocess.run(command, capture_output=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(proc.stdout)
            file = dest / expected["asset"]
            self.assertEqual(report["commit"], release["commit"])
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), expected["sha256"])
            self.assertEqual(file.stat().st_size, expected["size"])
            original = file.read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(file.read_bytes(), original)
