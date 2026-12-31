"""The API reference and the configuration page against the server itself. Needs the source of the server:
SENTINEL_SRC, or the directory Sentinel next to this repository; skipped without it."""
import os
import re
import unittest

from test_pages import DOCS, read

ROOT = os.path.dirname(DOCS)

SRC = os.environ.get("SENTINEL_SRC") or os.path.join(os.path.dirname(ROOT), "Sentinel")
ROUTE = re.compile(r"""\.route\(\s*['"](/[^'"]*)['"]""")


def plain(path):
    return re.sub(r"<[^>]*>", "*", path).rstrip("/") or "/"


def routes():
    found = set()
    for d, _, files in os.walk(os.path.join(SRC, "sentinel")):
        for name in files:
            if name.endswith(".py"):
                found.update(plain(r) for r in ROUTE.findall(read(os.path.join(d, name))))
    return found


def documented(name):
    """Paths in the method tables of the reference."""
    found = set()
    for line in read(os.path.join(DOCS, "dev", name)).split("\n"):
        m = re.match(r"\|\s*(?:GET|POST|PUT|DELETE|PATCH)[A-Z/, ]*\|(.*?)(?<!\\)\|", line)
        if m:
            found.update(plain(p.split("?")[0]) for p in re.findall(r"`(/[^`\s]*)`", m.group(1)))
    return found


@unittest.skipUnless(os.path.isfile(os.path.join(SRC, "config.yaml.example")), "the source of the server is not here")
class TestServerMatch(unittest.TestCase):
    def test_api_reference(self):
        server = routes()
        for name in ("api.md", "api.cs.md"):
            pages = documented(name)
            self.assertEqual(sorted(server - pages), [], f"{name}: routes of the server that are missing")
            self.assertEqual(sorted(pages - server), [], f"{name}: routes the server does not have")

    def test_configuration_keys(self):
        example = read(os.path.join(SRC, "config.yaml.example"))
        # Top level keys of the example, commented ones too when the server knows them (other comments look alike).
        known = read(os.path.join(SRC, "sentinel", "config.py")).split("_KNOWN_KEYS = {", 1)[1].split("}", 1)[0]
        keys = set(re.findall(r"^([a-z][a-z0-9_]+):(?:\s|$)", example, re.M))
        keys |= set(re.findall(r"^# ([a-z][a-z0-9_]+):(?:\s|$)", example, re.M)) & set(re.findall(r"'(\w+)'", known))
        for name in ("configuration.md", "configuration.cs.md"):
            text = read(os.path.join(DOCS, "admin", name))
            missing = [k for k in sorted(keys) if not re.search(rf"(?<![\w]){k}(?![\w])", text)]
            self.assertEqual(missing, [], name)


if __name__ == "__main__":
    unittest.main()
