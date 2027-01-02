#!/usr/bin/env python3
"""Проверка сайта перед выкладкой: файлы, ссылки, hreflang, sitemap, app-ads.txt, контраст цветов.

Запуск: python3 scripts/check.py [папка сайта, по умолчанию site]. Только стандартная библиотека.
Код выхода 0 — всё в порядке, 1 — есть ошибки (список в выводе).
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

BASE = "https://auterva.com"
REQUIRED = [
    "index.html",
    "ru/index.html",
    "privacy/index.html",
    "ru/privacy/index.html",
    "privacy/crayon-lasers/index.html",
    "ru/privacy/crayon-lasers/index.html",
    "privacy/idphoto/index.html",
    "ru/privacy/idphoto/index.html",
    "kk/privacy/idphoto/index.html",
    "es/privacy/idphoto/index.html",
    "404.html",
    "styles.css",
    "app-ads.txt",
    "robots.txt",
    "sitemap.xml",
    ".nojekyll",
]
# Языки сайта; en — без префикса и x-default, остальные — папкой /<язык>/.
LANGS = ("en", "ru", "kk", "es")
# Одна страница на разных языках: путь en → {язык: путь}. Страница без перевода на язык — без него и в hreflang.
GROUPS = {
    "/": {"ru": "/ru/"},
    "/privacy/": {"ru": "/ru/privacy/"},
    "/privacy/crayon-lasers/": {"ru": "/ru/privacy/crayon-lasers/"},
    "/privacy/idphoto/": {"ru": "/ru/privacy/idphoto/", "kk": "/kk/privacy/idphoto/", "es": "/es/privacy/idphoto/"},
}
# Пары «текст — фон», которые должны держать WCAG AA (4,5:1) в обеих темах.
CONTRAST = [("--fg", "--bg"), ("--dim", "--bg"), ("--link", "--bg"), ("--fg", "--card-bg"),
            ("--dim", "--card-bg"), ("--link", "--card-bg"), ("--fg", "--chip-bg"), ("--fg", "--hover-bg")]
APP_ADS_LINE = re.compile(
    r"^[a-z0-9.-]+\.[a-z]{2,}\s*,\s*[A-Za-z0-9-]+\s*,\s*(DIRECT|RESELLER)(\s*,\s*[A-Za-z0-9]+)?$")

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang = None
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.canonical = None
        self.alternates: dict[str, str] = {}
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.scripts = 0
        self.imgs_without_alt = 0
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta" and "name" in a:
            self.meta[a["name"]] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "")
            if rel == "canonical":
                self.canonical = a.get("href")
            elif rel == "alternate" and "hreflang" in a:
                self.alternates[a["hreflang"]] = a.get("href", "")
            elif rel == "stylesheet":
                self.links.append(a.get("href", ""))
        elif tag == "a":
            self.links.append(a.get("href", ""))
        elif tag == "script":
            self.scripts += 1
        elif tag == "img" and "alt" not in a:
            self.imgs_without_alt += 1
        elif tag == "h1":
            self.h1 += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def url_to_file(root: Path, path: str) -> Path:
    path = path.split("#")[0].split("?")[0]
    p = root / path.lstrip("/")
    return p / "index.html" if path.endswith("/") or p.is_dir() else p


def file_to_url(root: Path, f: Path) -> str:
    rel = f.relative_to(root).as_posix()
    return "/" + rel[: -len("index.html")] if rel.endswith("index.html") else "/" + rel


def check_html(root: Path) -> set[str]:
    pages: set[str] = set()
    for f in sorted(root.rglob("*.html")):
        url = file_to_url(root, f)
        name = f.relative_to(root).as_posix()
        p = Page()
        p.feed(f.read_text(encoding="utf-8"))
        if p.lang not in LANGS:
            err(f"{name}: lang={p.lang!r}, нужен один из {', '.join(LANGS)}")
        if not p.title.strip():
            err(f"{name}: нет <title>")
        if "viewport" not in p.meta:
            err(f"{name}: нет meta viewport")
        if p.h1 != 1:
            err(f"{name}: h1 — {p.h1}, нужен один")
        if p.scripts:
            err(f"{name}: есть <script> — сайт без скриптов")
        if p.imgs_without_alt:
            err(f"{name}: {p.imgs_without_alt} img без alt")
        for href in p.links:
            parts = urlsplit(href)
            if parts.scheme in ("http", "https", "mailto"):
                if parts.scheme == "http":
                    err(f"{name}: ссылка без https: {href}")
                continue
            if href.startswith("#"):
                if href[1:] not in p.ids:
                    err(f"{name}: якорь {href} не найден")
                continue
            if not href.startswith("/"):
                err(f"{name}: относительная ссылка {href!r} — пишите от корня")
                continue
            if not url_to_file(root, href).is_file():
                err(f"{name}: ссылка {href} ведёт в никуда")
        if name == "404.html":
            if "noindex" not in p.meta.get("robots", ""):
                err("404.html: нужен robots noindex")
            continue
        pages.add(url)
        if not p.meta.get("description"):
            err(f"{name}: нет meta description")
        if p.canonical != BASE + url:
            err(f"{name}: canonical {p.canonical!r}, ожидался {BASE + url}")
        en = url if url in GROUPS else next((k for k, v in GROUPS.items() if url in v.values()), None)
        if en is None:
            err(f"{name}: страницы нет в языковых группах GROUPS")
            continue
        want = {"en": BASE + en, **{lang: BASE + u for lang, u in GROUPS[en].items()}, "x-default": BASE + en}
        if p.alternates != want:
            err(f"{name}: hreflang {p.alternates}, ожидались {want}")
        url_lang = next((lang for lang in LANGS[1:] if url.startswith(f"/{lang}/")), "en")
        if p.lang != url_lang:
            err(f"{name}: язык {p.lang} не совпадает с адресом {url}")
    return pages


def check_sitemap(root: Path, pages: set[str]) -> None:
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    tree = ET.parse(root / "sitemap.xml")
    locs = {e.text.strip() for e in tree.getroot().findall("s:url/s:loc", ns)}
    want = {BASE + u for u in pages}
    if locs != want:
        err(f"sitemap.xml: адреса {sorted(locs)}, ожидались {sorted(want)}")


def check_text_files(root: Path) -> None:
    robots = (root / "robots.txt").read_text(encoding="utf-8")
    if f"Sitemap: {BASE}/sitemap.xml" not in robots:
        err("robots.txt: нет строки Sitemap")
    if re.search(r"^Disallow:\s*/\s*$", robots, re.M):
        err("robots.txt: сайт закрыт от поиска")
    for n, line in enumerate((root / "app-ads.txt").read_text(encoding="utf-8").splitlines(), 1):
        body = line.split("#")[0].strip()
        if body and not APP_ADS_LINE.match(body) and not re.match(r"^[a-z]+=", body):
            err(f"app-ads.txt:{n}: строка не по формату IAB: {line!r}")


def luminance(hex_color: str) -> float:
    rgb = [int(hex_color[i: i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_contrast(root: Path) -> None:
    css = (root / "styles.css").read_text(encoding="utf-8")
    tokens = dict((m[0], (m[1], m[2])) for m in re.findall(
        r"(--[a-z-]+):\s*light-dark\((#[0-9a-fA-F]{6}),\s*(#[0-9a-fA-F]{6})\)", css))
    for fg, bg in CONTRAST:
        if fg not in tokens or bg not in tokens:
            err(f"styles.css: нет токена {fg} или {bg}")
            continue
        for theme, i in (("светлая", 0), ("тёмная", 1)):
            r = ratio(tokens[fg][i], tokens[bg][i])
            if r < 4.5:
                err(f"styles.css: контраст {fg} на {bg} ({theme}) {r:.2f} < 4.5")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "site").resolve()
    for name in REQUIRED:
        if not (root / name).is_file():
            err(f"нет файла {name}")
    if errors:
        print("\n".join(errors))
        return 1
    pages = check_html(root)
    check_sitemap(root, pages)
    check_text_files(root)
    check_contrast(root)
    if errors:
        print("Ошибки:\n" + "\n".join(f"- {e}" for e in errors))
        return 1
    print(f"OK: {len(pages)} страниц, sitemap, robots.txt, app-ads.txt, контраст {len(CONTRAST) * 2} пар")
    return 0


if __name__ == "__main__":
    sys.exit(main())
