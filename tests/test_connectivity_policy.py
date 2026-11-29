import unittest
from unittest.mock import patch
from xilon.connectivity import probe
from xilon.natural import resolve_command

class ConnectivityPolicy(unittest.TestCase):
    def test_social_probes_require_cost_attestation(self):
        env={"X_API_KEY":"a","X_API_SECRET":"b","X_ACCESS_TOKEN":"c","X_ACCESS_SECRET":"d","XILON_LINKEDIN_TOKEN":"e"}
        with patch.dict("os.environ",env,clear=True), patch("xilon.connectivity.requests.get") as get:
            result=probe()
            get.assert_not_called()
        for platform in ("x","linkedin"):
            self.assertEqual(result["services"][platform]["state"],"cost_not_confirmed")
    def test_romanian_alias(self):
        self.assertEqual(resolve_command("Verifică conectivitatea"),"/connectivity")
