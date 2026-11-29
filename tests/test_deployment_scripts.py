import subprocess
import unittest
from pathlib import Path

class DeploymentScripts(unittest.TestCase):
    def test_shell_syntax(self):
        root=Path(__file__).resolve().parents[1]
        for name in ("check-update.sh","activate-update.sh"):
            with self.subTest(script=name):
                subprocess.run(["bash","-n",str(root/"scripts"/name)],check=True,capture_output=True)
