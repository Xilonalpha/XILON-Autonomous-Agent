import unittest
from xilon.batch_repair import permitted,validate_content

class PolicyXmlTests(unittest.TestCase):
    def test_scope(self):
        p="app/src/main/AndroidManifest.xml"
        self.assertFalse(permitted(p))
        self.assertTrue(permitted(p,True))
        self.assertFalse(permitted("app/src/main/res/xml/credentials.xml",True))
        self.assertFalse(permitted("app/src/../AndroidManifest.xml",True))
        self.assertFalse(permitted(".github/workflows/build.yml",True))
    def test_validation(self):
        p="app/src/main/AndroidManifest.xml"
        validate_content(p,"<manifest/>")
        with self.assertRaises(ValueError):
            validate_content(p,"<resources/>")
        with self.assertRaises(ValueError):
            validate_content(p,"<!DOCTYPE manifest><manifest/>")
