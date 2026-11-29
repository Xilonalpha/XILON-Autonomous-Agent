import unittest
from unittest.mock import patch
from xilon.deployment_gate import evaluate

class DeploymentGateTests(unittest.TestCase):
    @patch("xilon.deployment_gate.audit",return_value={"local_checks_passed":True})
    @patch("xilon.deployment_gate.inspect")
    def test_gate(self,inspect,audit):
        inspect.return_value={"database_ready":True,"telegram":{"token_present":True,"token_format_valid":True,"owner_id_valid":True},"dependencies":{"requests":True},"directories_writable":{"XILON_BACKUP_DIR":True}}
        self.assertTrue(evaluate()["local_activation_ready"])
        self.assertFalse(evaluate()["publication_authorized"])
        inspect.return_value["database_ready"]=False
        self.assertIn("database",evaluate()["blockers"])
        self.assertFalse(evaluate()["local_activation_ready"])
