import re
from pathlib import Path


def test_server_paths_are_not_given_to_the_old_account():
    old = re.compile(r"chown[^|`\n]*\ssentinel(:\w*)?\s[^|`\n]*(/var/(lib|log)/sentinel-commander|/etc/sentinel\b)")
    bad = [str(p) for p in (Path(__file__).parent.parent / "docs").rglob("*.md") if old.search(p.read_text(encoding="utf-8"))]
    assert not bad
