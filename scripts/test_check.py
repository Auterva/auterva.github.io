#!/usr/bin/env python3
"""Проверка самой проверки: на рабочем сайте — 0, на испорченных копиях — 1. Запуск: python3 scripts/test_check.py"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "scripts" / "check.py"


def run(site: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(CHECK), str(site)], capture_output=True, text=True)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = self.tmp / "site"
        shutil.copytree(ROOT / "site", self.site)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, old, new):
        f = self.site / name
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new, 1), encoding="utf-8")

    def assertFails(self, needle):
        r = run(self.site)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stdout)

    def test_site_passes(self):
        r = run(self.site)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_broken_link(self):
        self.edit("index.html", 'href="/privacy/">Privacy</a>', 'href="/nope/">Privacy</a>')
        self.assertFails("ведёт в никуда")

    def test_missing_file(self):
        (self.site / "app-ads.txt").unlink()
        self.assertFails("нет файла app-ads.txt")

    def test_bad_app_ads_line(self):
        with open(self.site / "app-ads.txt", "a", encoding="utf-8") as f:
            f.write("google.com pub-123 DIRECT\n")
        self.assertFails("app-ads.txt:3")

    def test_good_app_ads_line(self):
        with open(self.site / "app-ads.txt", "a", encoding="utf-8") as f:
            f.write("google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0\n")
        self.assertEqual(run(self.site).returncode, 0)

    def test_hreflang_mismatch(self):
        self.edit("ru/index.html", 'hreflang="ru" href="https://auterva.com/ru/"', 'hreflang="ru" href="https://auterva.com/ru/x/"')
        self.assertFails("hreflang")

    def test_hreflang_missing_language(self):
        self.edit("kk/privacy/idphoto/index.html",
                  '<link rel="alternate" hreflang="es" href="https://auterva.com/es/privacy/idphoto/">\n', "")
        self.assertFails("hreflang")

    def test_lang_does_not_match_url(self):
        self.edit("es/privacy/idphoto/index.html", '<html lang="es">', '<html lang="en">')
        self.assertFails("не совпадает с адресом")

    def test_sitemap_missing_page(self):
        self.edit("sitemap.xml", "<loc>https://auterva.com/ru/privacy/</loc>", "<loc>https://auterva.com/ru/old/</loc>")
        self.assertFails("sitemap.xml")

    def test_low_contrast(self):
        self.edit("styles.css", "--dim: light-dark(#5f6873,", "--dim: light-dark(#a0a0a0,")
        self.assertFails("контраст --dim")


if __name__ == "__main__":
    unittest.main()
