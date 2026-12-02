import unittest
from unittest.mock import patch
from xilon.work_plan import validate, execute, orchestrate

def step(key,tool="system",deps=None):
    return {"id":key,"tool":tool,"args":{},"depends_on":deps or []}

class WorkPlanTests(unittest.TestCase):
    def test_forward_dependency_rejected(self):
        with self.assertRaises(ValueError):
            validate([step("a",deps=["b"]),step("b")])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            validate([step("a"),step("a")])
    def test_unknown_tool_rejected(self):
        with self.assertRaises(ValueError):
            validate([step("a","shell")])
    @patch.dict("os.environ",{"XILON_WORK_TERMINAL":"1"})
    @patch("xilon.work_plan.dispatch",side_effect=[RuntimeError(),{"ok":True}])
    def test_failure_blocks_dependents(self,dispatch):
        events=[]
        result=execute([step("a"),step("b",deps=["a"]),step("c")],None,None,None,None,events.append)
        self.assertEqual(result["steps"],{"a":"failed","b":"blocked","c":"observed"})
        self.assertEqual(dispatch.call_count,2)
        self.assertFalse(result["verified"])
    @patch.dict("os.environ",{"XILON_WORK_TERMINAL":"1"})
    @patch("xilon.ai.generate",return_value={"plan":[step("a")]})
    @patch("xilon.work_plan.dispatch",return_value={"ok":True})
    def test_orchestrate_checkpoints(self,dispatch,generate):
        events=[]
        result=orchestrate("inspect",None,None,None,None,checkpoint=lambda h:events.append(list(h)))
        self.assertEqual(result["state"],"observations_collected")
        self.assertEqual(len(events),2)
        self.assertFalse(result["publication_authorized"])

    def test_remediation_arguments(self):
        item=step("a","repair_diagnose")
        with self.assertRaises(ValueError):
            validate([item])
        item["args"]={"incident":"notice","package":"example.app"}
        self.assertEqual(validate([item]),[item])
    def test_remediation_status_arguments(self):
        item=step("a","repair_status")
        item["args"]={"id":"a"*32}
        self.assertEqual(validate([item]),[item])
        item["args"]["extra"]="unexpected"
        with self.assertRaises(ValueError):
            validate([item])
