import unittest
from xilon.ci_report import evidence,summarize

class CIReportTests(unittest.TestCase):
    def test_instrumentation(self):
        e=evidence("com.xilon.jarvis.HologramStageTest > chatOpensFourWayProjectionAndReturnsToChat[emulator-5554 - 15] \x1b[31mFAILED\x1b[0m\njava.lang.AssertionError: Projection missing at 257,320\nERROR Failed to find ColorBuffer: 93")
        self.assertEqual(e["tests"][0]["class"],"com.xilon.jarvis.HologramStageTest")
        self.assertEqual(e["assertions"],["Projection missing at 257,320"])
        self.assertTrue(e["graphics_warning"])
    def test_summary_omits_raw_log(self):
        r={"repository":"owner/repo","failed_runs":[{"id":1,"diagnostics":[{"name":"test","log":{"excerpt":"unrelated raw log"}}]}]}
        self.assertNotIn("unrelated raw log",summarize(r))
    def test_unknown_result(self):
        self.assertIsNone(summarize({"message":"Salut"}))
