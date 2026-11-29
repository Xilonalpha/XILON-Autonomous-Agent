import unittest
from xilon.natural import resolve_command

class NaturalTests(unittest.TestCase):
    def test_romanian(self):
        self.assertEqual(resolve_command("Verifică motoarele!"),"/engine-health")
    def test_no_write(self):
        self.assertIsNone(resolve_command("publică aplicația"))
        self.assertIsNone(resolve_command("nu verifica motoarele"))
    def test_exact_id(self):
        self.assertEqual(resolve_command("Verifică compilarea "+"a"*32),"/pipeline-status "+"a"*32)
