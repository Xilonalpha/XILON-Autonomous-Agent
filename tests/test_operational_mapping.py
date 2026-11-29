import unittest
import json
from xilon.security_audit import audit

class OperationalMappingTests(unittest.TestCase):
    def test_target_contract(self):
        env={"XILON_REPOSITORIES":"owner/app","XILON_PACKAGES":"com.example.app","XILON_WORKFLOWS":"owner/app:android.yml","XILON_PACKAGE_REPOSITORIES":json.dumps({"com.example.app":"owner/app"})}
        for target in ({"workflow":"wrong.yml","artifact":"release"}, {"workflow":"android.yml","artifact":""}, None):
            env["XILON_REMEDIATION_TARGETS"]=json.dumps({"com.example.app":target})
            self.assertFalse(audit(env)["local_checks_passed"])
        env["XILON_REMEDIATION_TARGETS"]=json.dumps({"com.example.app":{"workflow":"android.yml","artifact":"release"}})
        self.assertTrue(audit(env)["local_checks_passed"])
        env["XILON_PACKAGES"]="invalid"
        self.assertFalse(audit(env)["local_checks_passed"])
