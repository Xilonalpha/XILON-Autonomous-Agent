import unittest
from xilon.coordination import execute_steps

class CoordinationTests(unittest.TestCase):
    def test_multiple(self):
        result=execute_steps("Verifică motoarele și apoi verifică contul Google Play",None,lambda c,s: c)
        self.assertEqual(len(result["steps"]),2)
        self.assertFalse(result["partial"])
    def test_unknown_blocks_all(self):
        result=execute_steps("verifica motoarele si publica aplicatia",None,lambda c,s:self.fail("executed"))
        self.assertIn("message",result)
    def test_partial(self):
        def route(c,s):
            if c=="/engine-health":
                raise RuntimeError()
            return {}
        result=execute_steps("verifica motoarele; verifica configurarea",None,route)
        self.assertTrue(result["partial"])
        self.assertEqual(result["steps"][1]["state"],"returned")
