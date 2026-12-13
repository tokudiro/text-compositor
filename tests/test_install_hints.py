"""インストールの案内に、playwrightのバージョンを直接書かない。

バージョンの指定は`pyproject.toml`の1か所だけにする。案内に書くと、Dependabotの更新で、すぐに食い違うため。
案内は、`[mermaid]`エクストラでインストールする形にする。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_install_hints_do_not_pin_playwright():
    files = [ROOT / "README.md", ROOT / "doc" / "guide.md", ROOT / "doc" / "guide-ja.md", ROOT / "requirements.txt",
             *sorted((ROOT / "doc" / "usage").glob("*.md")), *sorted((ROOT / "text_compositor").rglob("*.py"))]
    found = [str(p.relative_to(ROOT)) for p in files if re.search(r"playwright==\d", p.read_text(encoding="utf-8"))]
    assert not found, found
