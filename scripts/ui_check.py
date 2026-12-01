"""Automatic checks for the signs of an unfinished or inaccessible web page."""

import re
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
# (text colour variable, background variable) pairs used by the app
PAIRS = [
    ("ink", "paper"),
    ("ink", "page"),
    ("muted", "paper"),
    ("muted", "page"),
    ("on-brand", "brand"),
    ("brand", "paper"),
    ("good", "paper"),
    ("bad", "paper"),
]
EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿]")


def luminance(colour: str) -> float:
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    """WCAG contrast ratio, from 1 (same colour) to 21 (black on white)."""
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def check(web: Path) -> list[str]:
    html = (web / "index.html").read_text(encoding="utf-8")
    css = (web / "src" / "styles.css").read_text(encoding="utf-8")
    code = "".join(p.read_text(encoding="utf-8") for p in (web / "src").glob("*.tsx"))
    problems = []
    if not re.search(r"<html[^>]+lang=", html):
        problems.append("the page does not say its language")
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    if not title or title[1].strip().lower() in {"", "vite + react", "react app", "document"}:
        problems.append("the tab still has a default title")
    icon = re.search(r'rel="icon" href="([^"]+)"', html)
    if not icon or "vite" in icon[1] or not (web / "public" / icon[1]).exists():
        problems.append("the favicon is missing or the default one")
    if 'name="viewport"' not in html:
        problems.append("no viewport setting for phones")
    if re.search("lorem ipsum", html + code, re.I):
        problems.append("placeholder text is still there")
    if EMOJI.search("".join(re.findall(r"<h[1-3]>(.*?)</h[1-3]>", code))):
        problems.append("emoji in a heading")
    if any("alt=" not in tag for tag in re.findall(r"<img\b[^>]*>", code)):
        problems.append("an image has no alt text")
    ids = re.findall(r'<(?:input|textarea|select)\b[^>]*?\bid="([^"]+)"', code, re.S)
    labels = set(re.findall(r'htmlFor="([^"]+)"', code))
    problems += [f"field '{i}' has no label" for i in ids if i not in labels]
    if ":focus-visible" not in css:
        problems.append("keyboard focus is not shown")
    colours = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", css))
    for text, background in PAIRS:
        ratio = contrast(colours[text], colours[background])
        if ratio < 4.5:
            problems.append(f"low contrast {text} on {background}: {ratio:.1f}")
    return problems


def main() -> None:
    problems = check(WEB)
    print("\n".join(problems) or "UI checks passed.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
