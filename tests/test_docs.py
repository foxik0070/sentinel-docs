"""The documentation builds without warnings: no broken links, no pages missing
from the navigation and no invalid anchors. Sentinel's built-in viewer reads the same files."""
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which("mkdocs"), "mkdocs is not installed")
class TestBuild(unittest.TestCase):
    def test_strict_build(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["mkdocs", "build", "--strict", "-q", "-d", d], cwd=ROOT,
                               capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
