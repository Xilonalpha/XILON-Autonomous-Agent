import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xilon.live_database_check import verify

class LiveDatabaseTests(unittest.TestCase):
    def test_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.sqlite"
            b=Path(tmp)/"b.sqlite"
            a.touch()
            b.touch()
            with patch("pathlib.Path.read_bytes",return_value=b"XILON_DB="+os.fsencode(a)+b"\0SECRET=hidden\0"):
                verify(123,str(a))
                with self.assertRaises(ValueError):
                    verify(123,str(b))
            with patch("pathlib.Path.read_bytes",return_value=b"OTHER=value\0"):
                with self.assertRaises(ValueError):
                    verify(123,str(a))
