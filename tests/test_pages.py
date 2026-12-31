"""Checks of the pages that need nothing but Python, so they run everywhere:
internal links and anchors, and advice that must not come back."""
import os
import re
import unicodedata
import unittest

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")


def pages():
    for d, _, files in os.walk(DOCS):
        for name in files:
            if name.endswith(".md"):
                yield os.path.join(d, name)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def prose(text):
    """The lines outside code blocks."""
    fence = ""
    for line in text.split("\n"):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1).startswith(fence):
                fence = ""
        elif m:
            fence = m.group(1)
        else:
            yield line


def slug(heading):
    """The anchor Python-Markdown makes of a heading, in mkdocs and in the built-in viewer."""
    heading = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"<[^>]+>|[`*]", "", heading)
    heading = unicodedata.normalize("NFKD", heading).encode("ascii", "ignore").decode("ascii")
    heading = re.sub(r"[^\w\s-]", "", heading).strip().lower()
    return re.sub(r"[-\s]+", "-", heading)


def anchors(text):
    found = set()
    for line in prose(text):
        found.update(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", line))
        m = HEADING.match(line)
        if not m:
            continue
        own = re.search(r"\{:?\s*#([\w-]+)[^}]*\}\s*$", m.group(2))
        if own:
            found.add(own.group(1))
            continue
        base = name = slug(m.group(2))
        n = 0
        while name in found:
            n += 1
            name = f"{base}_{n}"
        found.add(name)
    return found


class TestLinks(unittest.TestCase):
    def test_links_and_anchors(self):
        bad = []
        for page in pages():
            for line in prose(read(page)):
                for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
                    if re.match(r"[a-z][a-z0-9+.-]*:|/", target, re.I):
                        continue
                    path, _, anchor = target.partition("#")
                    goal = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
                    # A Czech page links to the English name; its Czech version is shown.
                    if page.endswith(".cs.md") and goal.endswith(".md") and not goal.endswith(".cs.md"):
                        czech = goal[:-3] + ".cs.md"
                        goal = czech if os.path.isfile(czech) else goal
                    if not os.path.isfile(goal):
                        bad.append(f"{os.path.relpath(page, DOCS)}: {target} (no such file)")
                    elif anchor and goal.endswith(".md") and anchor not in anchors(read(goal)):
                        bad.append(f"{os.path.relpath(page, DOCS)}: {target} (no such heading)")
        self.assertEqual(bad, [])


class TestAdvice(unittest.TestCase):
    def test_troubleshooting_destroys_nothing(self):
        text = read(os.path.join(DOCS, "TROUBLESHOOTING.md"))
        for harmful in (r"Delete `sentinel_state", r"\bfuser\b.*-k", r"DELETE FROM user_totp(?![\s\S]*quick_check)"):
            self.assertNotRegex(text, harmful)

    def test_troubleshooting_is_current(self):
        text = read(os.path.join(DOCS, "TROUBLESHOOTING.md"))
        for old in ("v2026.11", "ollama pull", "Sentinel.service", "MaxMind", "conf/id_ed25519", "mkdocs",
                    "/var/log/sentinel-commander/logs/sentinel_state.db"):
            self.assertNotIn(old, text)

    def test_sudoers_never_allows_any_mount(self):
        for name in ("host-setup.md", "host-setup.cs.md"):
            for line in read(os.path.join(DOCS, name)).split("\n"):
                if "NOPASSWD:" in line and "/bin/mount" in line:
                    self.assertRegex(line, r'NOPASSWD: /bin/mount "", /bin/mount -a$')

    def test_proxy_has_no_package_to_install(self):
        for name in ("proxy.md", "proxy.cs.md"):
            self.assertNotRegex(read(os.path.join(DOCS, "components", name)), r"sentinel-proxy[_-]\*\.(deb|rpm)")


if __name__ == "__main__":
    unittest.main()
