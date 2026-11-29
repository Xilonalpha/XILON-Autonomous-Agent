import unittest
from io import BytesIO
from PIL import Image
from xilon.visual_evidence import inspect_image

class VisualEvidenceTests(unittest.TestCase):
    def test_png(self):
        buffer=BytesIO()
        Image.new("RGB",(32,32)).save(buffer,format="PNG")
        result=inspect_image(buffer.getvalue())
        self.assertEqual(result["width"],32)
        self.assertFalse(result["semantic_analysis_verified"])
    def test_empty(self):
        with self.assertRaises(ValueError):
            inspect_image(b"")
