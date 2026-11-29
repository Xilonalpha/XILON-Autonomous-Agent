import unittest
from pathlib import Path

class UpdateIsolation(unittest.TestCase):
    def test_candidate_tests_use_clean_environment(self):
        root=Path(__file__).resolve().parents[1]
        for name in ("check-update.sh","activate-update.sh"):
            script=(root/"scripts"/name).read_text()
            lines=[line for line in script.splitlines() if "-m unittest discover" in line]
            self.assertEqual(len(lines),1)
            self.assertIn("env -i",lines[0])
            self.assertIn('XILON_DB="$stage/test-home/test.sqlite"',lines[0])
            self.assertIn('HOME="$stage/test-home"',lines[0])
