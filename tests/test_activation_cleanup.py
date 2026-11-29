import unittest
from pathlib import Path

class ActivationCleanup(unittest.TestCase):
    def test_candidate_cleanup_is_bounded(self):
        script=(Path(__file__).resolve().parents[1]/"scripts"/"activate-update.sh").read_text()
        self.assertIn('[[ ! -e "$candidate_env" && ! -L "$candidate_env" ]]',script)
        self.assertIn('if [[ "$keep_candidate" == 0 && -n "$next" ]]',script)
        self.assertLess(script.index("keep_candidate=1"),script.index('sudo systemctl stop "$service"'))
