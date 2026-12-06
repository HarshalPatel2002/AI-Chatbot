import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class AppSmokeTest(unittest.TestCase):
    def test_app_flow_with_stubs(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "CHATBOT_DATA_DIR": tmp}  # never touches the real database
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tests" / "_app_runner.py"), str(ROOT)],
                capture_output=True, text=True, env=env, timeout=120,
            )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("APP SMOKE OK", proc.stdout)

    def test_voice_component_has_single_source_of_truth(self):
        self.assertTrue((ROOT / "ui" / "voice_mic_component" / "index.html").is_file())
        self.assertNotIn("VOICE_MIC_HTML", (ROOT / "ui" / "components" / "voice_input.py").read_text())


if __name__ == "__main__":
    unittest.main()
