import io
import zipfile
import unittest
from xilon.artifacts import select_bundle

class ArtifactTests(unittest.TestCase):
    def test_one_bundle(self):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w") as z:
            z.writestr("build/app.aab",b"data")
        with zipfile.ZipFile(buffer) as z:
            self.assertEqual(select_bundle(z).filename,"build/app.aab")
    def test_multiple(self):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w") as z:
            z.writestr("a.aab",b"a")
            z.writestr("b.aab",b"b")
        with zipfile.ZipFile(buffer) as z:
            with self.assertRaises(ValueError):
                select_bundle(z)
