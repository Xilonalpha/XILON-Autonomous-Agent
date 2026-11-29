import unittest
from xilon.core import Store
from xilon.apply import apply_draft

class ApplyTest(unittest.TestCase):
    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            apply_draft(Store(":memory:"), "../bad")

    def test_missing(self):
        with self.assertRaises(ValueError):
            apply_draft(Store(":memory:"), "a"*32)

    def test_workflow_denied(self):
        s=Store(":memory:")
        job=s.enqueue("repair")
        s.claim()
        s.finish(job, {"state":"draft_unverified","path":".github/workflows/check.yml"})
        with self.assertRaises(ValueError):
            apply_draft(s,job)
