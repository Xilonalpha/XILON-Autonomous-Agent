import unittest
from xilon.privacy_audit import inspect_text

class DataSafetyEvidenceTests(unittest.TestCase):
    def test_manifest_flags(self):
        r=inspect_text("AndroidManifest.xml",'<manifest xmlns:android="http://schemas.android.com/apk/res/android"><uses-permission android:name="android.permission.READ_CONTACTS"/><application android:usesCleartextTraffic="true"><activity android:name=".Main" android:exported="true"/></application></manifest>')
        self.assertIn("contacts",r["signals"])
        self.assertEqual(r["application_flags"]["usesCleartextTraffic"],"true")
        self.assertEqual(r["exported_components"][0]["name"],".Main")
    def test_network_rules(self):
        r=inspect_text("network_security_config.xml",'<network-security-config><base-config cleartextTrafficPermitted="false"/></network-security-config>')
        self.assertEqual(r["cleartext_rules"][0]["permitted"],"false")
    def test_tls_signals(self):
        r=inspect_text("Network.kt","val manager: X509TrustManager\nval url = \"http://example.org\"")
        self.assertEqual(r["signal_lines"]["tls_override"],[1])
        self.assertEqual(r["signal_lines"]["cleartext_url"],[2])
