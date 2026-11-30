import unittest
from xilon.gradle_repair import replace_version

class GradleRepairTests(unittest.TestCase):
    def test_sdk(self):
        self.assertEqual(replace_version("app/build.gradle.kts","android {\n    targetSdk = 35\n}\n","targetSdk","35","36"),"android {\n    targetSdk = 36\n}\n")
    def test_billing(self):
        self.assertEqual(replace_version("app/build.gradle","implementation 'com.android.billingclient:billing:7.0.0'\n","billing","7.0.0","8.0.0"),"implementation 'com.android.billingclient:billing:8.0.0'\n")
    def test_reject(self):
        for path,content in [("other.gradle","targetSdk = 35"),("app/build.gradle","targetSdk = 35\ntargetSdk = 35"),("app/build.gradle","// targetSdk = 35"),("app/build.gradle","/*\ntargetSdk = 35\n*/")]:
            with self.assertRaises(ValueError):
                replace_version(path,content,"targetSdk","35","36")
