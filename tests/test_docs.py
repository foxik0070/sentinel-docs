"""Dokumentace se postavi bez varovani: zadne rozbite odkazy, chybejici stranky
v navigaci ani neplatne kotvy. Vestaveny prohlizec v Sentinelu cte tytez soubory."""
import os
import shutil
import subprocess
import tempfile
import unittest

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which("mkdocs"), "mkdocs neni nainstalovany")
class TestSestaveni(unittest.TestCase):
    def test_strict_build(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["mkdocs", "build", "--strict", "-q", "-d", d], cwd=KOREN,
                               capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
