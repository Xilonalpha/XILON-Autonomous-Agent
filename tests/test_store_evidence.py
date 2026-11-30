import unittest
from xilon.store_evidence import inspect_text

class StoreEvidenceTests(unittest.TestCase):
    def test_identity(self):
        r=inspect_text("AndroidManifest.xml",'<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:label="@string/app_name" android:icon="@mipmap/ic_launcher"><activity android:name=".Main"><intent-filter><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>')
        self.assertEqual(r["identity"]["label"],"@string/app_name")
        self.assertEqual(r["launcher_overrides"][0]["name"],".Main")
    def test_labels(self):
        self.assertEqual(inspect_text("strings.xml",'<resources><string name="app_name">Example</string></resources>')["labels"],{"app_name":"Example"})
    def test_hosts_only(self):
        r=inspect_text("Sources.kt",'val source = "https://example.org/api?token=secret"\n// disclaimer')
        self.assertEqual(r["url_hosts"],["example.org"])
        self.assertEqual(r["attribution_lines"],[2])
