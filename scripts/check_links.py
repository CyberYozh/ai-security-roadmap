"""Проверить пути и якоря в Markdown репозитория без сети."""
import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE = re.compile(r"(`+).*?\1")
HEADER = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
DEFINITION = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))")
INLINE = re.compile(r"\]\(\s*(?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))(?:\s+[\"'][^\"']*[\"'])?\s*\)")
REFERENCE = re.compile(r"\[([^\[\]]+)\]\[([^\[\]]*)\]")
HTML_ANCHOR = re.compile(r'<a\s+[^>]*(?:id|name)=["\']([^"\']+)["\']', re.I)
HTML_IMAGE = re.compile(r"""<img\b[^>]*?\s+src\s*=\s*["']([^"']+)["']""", re.I)


def visible_lines(text):
    """Пропустить fenced code, сохранив исходные номера строк."""
    fence = ""
    for i, line in enumerate(text.splitlines(), 1):
        mark = FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line[mark.end():].strip():
                fence = ""
        elif mark:
            fence = mark[1]
        else:
            yield i, line


def anchors(lines):
    result = set()
    for _, line in lines:
        result.update(HTML_ANCHOR.findall(line))
        heading = HEADER.match(line)
        if heading:
            title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading[1])
            base = re.sub(r"[^\w\- ]", "", html.unescape(title).lower()).replace(" ", "-")
            slug = base
            suffix = 1
            while slug in result:
                slug = f"{base}-{suffix}"
                suffix += 1
            result.add(slug)
    return result


def normalize_label(label):
    return " ".join(label.casefold().split())



def check(root):
    root = root.resolve()
    pages = {}
    for path in sorted(root.rglob("*.md")):
        if not any(part.startswith(".") for part in path.relative_to(root).parts):
            pages[path] = list(visible_lines(path.read_text(encoding="utf-8")))
    page_anchors = {path: anchors(lines) for path, lines in pages.items()}
    errors = []
    for page, lines in pages.items():
        labels = set()
        targets = []
        usages = []
        for number, line in lines:
            clean = CODE.sub("code", line)
            for src in HTML_IMAGE.findall(clean):
                targets.append((number, html.unescape(src)))
            definition = DEFINITION.match(clean)
            if definition:
                labels.add(normalize_label(definition[1]))
                targets.append((number, definition[2] or definition[3]))
                continue
            for m in INLINE.finditer(clean):
                targets.append((number, m[1] or m[2]))
            for m in REFERENCE.finditer(clean):
                usages.append((number, normalize_label(m[2] or m[1])))
        for number, label in usages:
            if label not in labels:
                errors.append(f"{page.relative_to(root)}:{number} — неизвестная ссылка [{label}]")
        for number, target in targets:
            url = urlsplit(target)
            if url.scheme in ("http", "https", "mailto") or url.netloc:
                continue
            local = (page.parent / unquote(url.path)).resolve() if url.path else page
            if not local.is_relative_to(root) or not local.exists():
                errors.append(f"{page.relative_to(root)}:{number} — недоступный путь {target}")
                continue
            if local.is_dir():
                local = local / "README.md"
            if url.fragment and local.suffix.lower() == ".md":
                if unquote(url.fragment) not in page_anchors.get(local, set()):
                    errors.append(f"{page.relative_to(root)}:{number} — неизвестный якорь {target}")
    return errors


if __name__ == "__main__":
    problems = check(ROOT)
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("Внутренние ссылки и якоря Markdown проверены.")
    raise SystemExit(bool(problems))
