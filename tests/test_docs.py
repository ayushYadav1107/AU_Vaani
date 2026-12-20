"""Every relative link, section link and image in the repository's Markdown must lead somewhere."""
import re
from pathlib import Path

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "README.md", *(p for d in ("backend", "benchmark", "data", "deploy", "docs", "kb", "tests") for p in (ROOT / d).rglob("*.md")),
         ROOT / "web" / "README.md"]


def slug(heading):  # GitHub's rule, and the one in web/src/Docs.tsx
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", re.sub(r"[*`]", "", heading).lower()).strip())


def test_links_and_images_resolve():
    text = {p: re.sub(r"```.*?```|<!--.*?-->", "", p.read_text(encoding="utf-8"), flags=re.S) for p in FILES}
    anchors = {p: {slug(h) for h in re.findall(r"^#+ (.+)$", t, re.M)} | set(re.findall(r'id="([\w-]+)"', t)) for p, t in text.items()}
    # the API page also shows every endpoint, under its summary
    anchors[ROOT / "docs/guide/api.md"] |= {slug(op["summary"]) for ops in app.openapi()["paths"].values() for op in ops.values()}
    bad = []
    for page, t in text.items():
        for target in re.findall(r"\]\(([^)\s]+)\)", t) + re.findall(r'(?:href|src)="([^"]+)"', t):
            if re.match(r"https?:|mailto:|/", target):
                continue
            path, _, anchor = target.partition("#")
            file = (page.parent / path).resolve() if path else page
            if not file.exists() or (anchor and anchor not in anchors.get(file, ())):
                bad.append(f"{page.relative_to(ROOT)} -> {target}")
    assert len(text) > 25 and not bad, bad
