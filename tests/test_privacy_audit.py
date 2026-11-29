import unittest
from xilon.privacy_audit import inspect_text

class PrivacyAuditTests(unittest.TestCase):
    def test_manifest(self):
        text='<manifest xmlns:android="http://schemas.android.com/apk/res/android"><uses-permission android:name="android.permission.RECORD_AUDIO"/></manifest>'
        result=inspect_text("AndroidManifest.xml",text)
        self.assertIn("microphone",result["signals"])
        self.assertEqual(result["permissions"],["android.permission.RECORD_AUDIO"])
    def test_no_claim(self):
        self.assertEqual(inspect_text("Main.kt","class Main")["signals"],[])
