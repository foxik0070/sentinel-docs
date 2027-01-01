"""The page "What's new" names the released version of every component, so a release cannot be forgotten. Needs the
other components next to this repository (the superproject); a missing one is skipped."""
import os
import re
import subprocess
import unittest

from test_pages import DOCS, read

SUPER = os.environ.get("SENTINEL_SUPER") or os.path.dirname(os.path.dirname(DOCS))

# component -> (directory, file with the version, names used on the English and on the Czech page)
COMPONENTS = {
    "server": ("Sentinel", "sentinel/config.py", "v", "v"),
    "agent": ("sentinel-agent", "VERSION", "agent", "agent"),
    "Alert": ("sentinel-alert", "conf.py", "Alert", "Alertu|Alert"),
    "gateway": ("sentinel-ai-gateway", "VERSION", "gateway", "brána"),
    "Aegis": ("sentinel-aegis", "VERSION", "Aegis", "Aegis"),
    "Overwatch": ("sentinel-overwatch", "VERSION", "Overwatch", "Overwatch"),
    "console": ("sentinel-console", "console_base.py", "console", "konzole"),
    "app": ("sentinel-app", None, "application|app", "aplikaci|aplikace|app"),
    "dashboard": ("sentinel-dashboard", "VERSION", "dashboard", "dashboard"),
    "notify": ("sentinel-notify", "VERSION", "notify", "notify"),
    "HW robot": ("sentinel-hw", "VERSION", "HW robot", "HW robot"),
}
VERSION = re.compile(r"20\d\d\.\d+\.\d+")


def released(directory, name):
    """The released version, or None when the component is not here."""
    path = os.path.join(SUPER, directory)
    if name is None:
        # The application is released by building its APK, after the version is in the sources: its tags count.
        try:
            tags = subprocess.run(["git", "-C", path, "tag", "--sort=-v:refname"], capture_output=True, text=True,
                                  timeout=30).stdout if os.path.exists(os.path.join(path, ".git")) else ""
        except OSError:
            tags = ""
        found = VERSION.search(tags)
        return found.group(0) if found else None
    path = os.path.join(path, name)
    if not os.path.isfile(path):
        return None
    text = read(path)
    if name != "VERSION":
        text = "\n".join(line for line in text.split("\n") if re.match(r"VERSION\s*=", line))
    found = VERSION.search(text)
    return found.group(0) if found else None


def named(text, names, version):
    """Is the version written after one of the names: in full, or for 2026.12 also as its last number (agent 133).
    From 2027 the numbering restarts at 001 every month, so only the full version says which one is meant."""
    year, month, number = version.split(".")
    if names == "v":
        return "v" + version in text
    full = r"v?%s\.%s\." % (year, month)
    prefix = "(?:%s)%s" % (full, "?" if year == "2026" else "")
    return bool(re.search(r"(?i)(?:%s)(?: |-)%s(?:\d+[–-])?%s(?![\d.]\d)" % (names, prefix, number), text))


class TestVersions(unittest.TestCase):
    def test_whats_new_names_every_released_version(self):
        found = {c: released(d, f) for c, (d, f, _, _) in COMPONENTS.items()}
        if not any(found.values()):
            self.skipTest("the other components are not here")
        missing = []
        for page, column in (("whats-new.md", 2), ("whats-new.cs.md", 3)):
            text = read(os.path.join(DOCS, "reference", page))
            missing += [f"{page}: {c} {v}" for c, v in found.items() if v and not named(text, COMPONENTS[c][column], v)]
        self.assertEqual(missing, [])


class TestNamed(unittest.TestCase):
    def test_a_new_month_is_not_satisfied_by_an_older_version(self):
        self.assertTrue(named("agent 133, Alert 098", "agent", "2026.12.133"))
        self.assertTrue(named("agent 2027.01.001", "agent", "2027.01.001"))
        self.assertTrue(named("v2027.01.001", "v", "2027.01.001"))
        for old in ("agent 001", "agent 2026.12.001", "v2026.12.001"):
            self.assertFalse(named(old, "agent", "2027.01.001"), old)


class TestFindingIndex(unittest.TestCase):
    def test_every_kind_has_an_anchor_of_its_own(self):
        pages = [read(os.path.join(DOCS, "user", n)) for n in ("finding-index.md", "finding-index.cs.md")]
        ids = [re.findall(r'<a id="k-([^"]+)">', p) for p in pages]
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(len(ids[0]), len(set(ids[0])))
        # Further rows of a kind that already has its anchor stay without one.
        rows = [re.match(r"\| `([a-z0-9_*]+)`", r) for p in pages for r in p.split("\n")]
        self.assertEqual([m.group(1) for m in rows if m and m.group(1) not in ids[0]], [])


if __name__ == "__main__":
    unittest.main()
