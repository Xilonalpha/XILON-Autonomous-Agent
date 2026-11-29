import unittest
from xilon.retry_controller import candidates, MAX_RETRIES

class RetryTests(unittest.TestCase):
    def test_paths(self):
        self.assertEqual(candidates([{"excerpt":"error app/src/main/Test.kt:12"}]),["app/src/main/Test.kt"])
    def test_no_evidence(self):
        self.assertEqual(candidates([{"excerpt":"network failure"}]),[])
    def test_traversal(self):
        self.assertEqual(candidates([{"excerpt":"app/src/../Secret.kt"}]),[])
    def test_limit(self):
        self.assertEqual(MAX_RETRIES,3)
