"""Both languages keep the same shape, the built-in viewer can show every page, and nothing
points at a real machine. Samples of configuration parse."""
import configparser
import ipaddress
import os
import re
import unittest

from test_pages import DOCS, FENCE, HEADING, pages, prose, read

try:
    import yaml
except ImportError:
    yaml = None

# Addresses that may be written: documentation ranges and loopback. Other ones only as a network (x.x.x.x/nn).
EXAMPLES = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "127.0.0.0/8", "0.0.0.0/32")]
# Hosts that may be named: reserved for examples, or public services the pages really send the reader to.
EXAMPLE_HOSTS = re.compile(r"(^|\.)(example\.(com|org|net)|example|localhost)$")
PUBLIC_HOSTS = {"age-encryption.org", "console.cloud.google.com", "db-ip.com", "docs.google.com", "example.webhook.office.com",
                "github.com", "hooks.slack.com", "manual.mikrotik.com", "ntfy.sh", "repo.foxik-iot.cz", "testmynids.org"}
# What Python-Markdown in Sentinel does not render (mkdocs would): tabs, folded blocks, keys, marks.
UNSUPPORTED = re.compile(r"^\s*(\?\?\?\+?|===)\s|^\s*~~~|\+\+[a-z0-9]+(\+[a-z0-9]+)+\+\+|(?<![=\w])==[^=\s][^=]*[^=\s]==(?!=)")
TASK = re.compile(r"^\s*[-*] \[[ xX]\] ")
# The checklist of the installation page is shown by the built-in viewer with plain "[ ]", which is readable.
TASKS_ALLOWED = {os.path.join("admin", "installation.md"), os.path.join("admin", "installation.cs.md")}


def shape(text):
    """(headings per level, code blocks, table rows)"""
    levels, rows = [], 0
    for line in prose(text):
        m = HEADING.match(line)
        if m:
            levels.append(len(m.group(1)))
        rows += line.lstrip().startswith("|")
    blocks, fence = 0, ""
    for line in text.split("\n"):
        m = FENCE.match(line)
        if m and not fence:
            fence, blocks = m.group(1), blocks + 1
        elif m and m.group(1).startswith(fence):
            fence = ""
    return levels, blocks, rows


class TestLanguages(unittest.TestCase):
    def test_both_languages_have_the_same_shape(self):
        bad = []
        for page in pages():
            czech = page[:-3] + ".cs.md"
            # What's new is written by release and is not a translation line by line.
            if page.endswith(".cs.md") or not os.path.isfile(czech) or page.endswith(("whats-new.md", "whats-new-archive.md")):
                continue
            if shape(read(page)) != shape(read(czech)):
                bad.append(os.path.relpath(page, DOCS))
        self.assertEqual(bad, [])


class TestViewer(unittest.TestCase):
    def test_only_syntax_the_built_in_viewer_renders(self):
        bad = []
        for page in pages():
            name = os.path.relpath(page, DOCS)
            for line in prose(read(page)):
                bare = re.sub(r"`[^`]*`", "", line)
                if UNSUPPORTED.search(bare) or (TASK.match(bare) and name not in TASKS_ALLOWED):
                    bad.append(f"{name}: {line.strip()[:80]}")
        self.assertEqual(bad, [])


class TestSamples(unittest.TestCase):
    @unittest.skipUnless(yaml, "PyYAML is not installed")
    def test_yaml_and_ini_blocks_parse(self):
        bad = []
        for page in pages():
            lang, indent, block, fence = "", 0, [], ""
            for number, line in enumerate(read(page).split("\n"), 1):
                m = FENCE.match(line)
                if not fence:
                    if m:
                        fence, block = m.group(1), []
                        lang, indent = line.strip()[len(fence):].strip().split(" ")[0], len(line) - len(line.lstrip())
                elif m and m.group(1).startswith(fence):
                    fence = ""
                    text = "\n".join(block)
                    try:
                        if lang in ("yaml", "yml"):
                            list(yaml.safe_load_all(text))
                        elif lang == "ini":
                            # a fragment may lack its section; a systemd drop-in repeats ExecStart= on purpose
                            parser = configparser.ConfigParser(interpolation=None, strict=False)
                            parser.read_string(text if text.lstrip().startswith(("[", "#", ";")) else "[x]\n" + text)
                    except (yaml.YAMLError, configparser.Error) as e:
                        bad.append(f"{os.path.relpath(page, DOCS)}:{number}: {str(e)[:100]}")
                else:
                    block.append(line[indent:])
        self.assertEqual(bad, [])


class TestExamplesOnly(unittest.TestCase):
    def test_addresses(self):
        bad = []
        for page in pages():
            for found, mask in re.findall(r"(?<![\w.])((?:\d{1,3}\.){3}\d{1,3})(/\d{1,2})?(?![\w.]*\d)", read(page)):
                if mask and mask != "/32":
                    continue
                try:
                    address = ipaddress.ip_address(found)
                except ValueError:
                    continue
                if not any(address in net for net in EXAMPLES):
                    bad.append(f"{os.path.relpath(page, DOCS)}: {found}")
        self.assertEqual(bad, [])

    def test_hosts(self):
        bad = []
        for page in pages():
            text = read(page)
            for host in re.findall(r"https?://([A-Za-z0-9.-]+)", text) + re.findall(r"[\w.+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)", text):
                host = host.lower().rstrip(".")
                if "." not in host or re.fullmatch(r"[\d.]+", host) or EXAMPLE_HOSTS.search(host) or host in PUBLIC_HOSTS:
                    continue
                bad.append(f"{os.path.relpath(page, DOCS)}: {host}")
        self.assertEqual(sorted(set(bad)), [])


if __name__ == "__main__":
    unittest.main()
