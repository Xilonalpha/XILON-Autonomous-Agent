import os
import tempfile
import unittest
from pathlib import Path
from xilon.live_database_check import verify

class LiveDatabaseTests(unittest.TestCase):
    def test_real_files_and_legacy_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            proc=root/"proc"
            pid=proc/"123"
            pid.mkdir(parents=True)
            work=root/"worker"
            work.mkdir()
            a=work/"xilon.sqlite"
            b=work/"other.sqlite"
            a.touch()
            b.touch()
            (pid/"cwd").symlink_to(work,target_is_directory=True)
            for env in (b"OTHER=value\0",b"XILON_DB=xilon.sqlite\0",b"XILON_DB="+os.fsencode(a)+b"\0"):
                (pid/"environ").write_bytes(env)
                verify(123,str(a),proc)
                with self.assertRaises(ValueError):
                    verify(123,str(b),proc)
            (pid/"environ").write_bytes(b"XILON_DB=xilon.sqlite\0XILON_DB=other.sqlite\0")
            with self.assertRaises(ValueError):
                verify(123,str(a),proc)
            with self.assertRaises(ValueError):
                verify(0,str(a),proc)
