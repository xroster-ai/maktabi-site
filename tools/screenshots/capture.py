#!/usr/bin/env python3
"""
Capture the screens shown on maktabi.org from a running Maktabi Law server .

Called by refresh.sh; can also be run alone against a server that is already running:
    python capture.py --law http://127.0.0.1:18911 --law-sessions /tmp/x/data/screens-sessions.json --out ../../assets/screens

Needs Playwright for Python (installed by refresh.sh under /tmp, never in this repository) and a Chrome/Chromium
(--chrome, default: the one Playwright installed, else /usr/bin/google-chrome).

For every screen: a PNG at device scale 2, then  <name>-<lang>@2x.webp  and  <name>-<lang>@1x.webp  (half size).
Telephone numbers and identity numbers are masked on the page before the capture, even though the demo data is
invented. The list of screens, their sizes and their alternative texts (FR / AR) is written to screens.json.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import struct
import sys
import time
from pathlib import Path

DESKTOP = {"width": 1280, "height": 800}
PHONE = {"width": 390, "height": 844}

# Alternative texts, also used as captions on the site. Keep them factual: what the screen shows.
ALT = {
    "law-today": ("Maktabi : la page Aujourd'hui, avec les rappels, les audiences du jour, les rendez-vous et les tâches.",
                  "مكتبي: صفحة اليوم، مع التذكيرات وجلسات اليوم والمواعيد والمهام."),
    "law-matter": ("Maktabi : la page d'un dossier, avec la prochaine audience, les délais ouverts et ses onglets "
                   "Procédure, Documents, Rédaction, Honoraires, Analyse IA.",
                   "مكتبي: صفحة ملف، مع الجلسة المقبلة والآجال المفتوحة وتبويباته: المسطرة، الوثائق، التحرير، الأتعاب، "
                   "تحليل الذكاء الاصطناعي."),
    "law-hearings": ("Maktabi : la liste des audiences, par jour et par tribunal, prête à imprimer.",
                     "مكتبي: قائمة الجلسات، حسب اليوم والمحكمة، جاهزة للطباعة."),
    "law-editor": ("Maktabi : l'éditeur de rédaction, avec les champs du dossier surlignés dans le texte et la liste "
                   "des variables.",
                   "مكتبي: محرر الوثائق، مع حقول الملف مميزة داخل النص ولائحة المتغيرات."),
    "law-fee-note": ("Maktabi : une note d'honoraires émise, avec la TVA, les paiements reçus et le reste à payer.",
                     "مكتبي: مذكرة أتعاب صادرة، مع الضريبة على القيمة المضافة والأداءات المتوصل بها والباقي."),
    "law-payments": ("Maktabi : Honoraires › Encaissements, tous les paiements d'une période, par mode de paiement.",
                     "مكتبي: الأتعاب › المقبوضات، كل أداءات فترة معينة، حسب طريقة الأداء."),
    "law-ai": ("Maktabi : une analyse IA du dossier ouverte par-dessus le dossier, avec le résumé, les délais "
               "calculés par Maktabi et les prochaines étapes.",
               "مكتبي: تحليل ملف بالذكاء الاصطناعي مفتوح فوق الملف، مع الملخص والآجال التي يحسبها مكتبي والخطوات "
               "المقبلة."),
    "law-portal": ("Maktabi : l'espace client sur un téléphone, avec l'état du dossier, la prochaine audience et les "
                   "messages.",
                   "مكتبي: فضاء الموكل على الهاتف، مع حالة الملف والجلسة المقبلة والرسائل."),
    "law-dark": ("Maktabi en apparence sombre : la liste des audiences.",
                 "مكتبي بالمظهر الداكن: قائمة الجلسات."),
}

MASK_JS = r"""
() => {
  const phone = /\+\d{2,3}(?:[\s .-]?\d{1,4}){3,6}/g;
  const ident = /\b(?:[A-Z]{1,2}\d{5,7}|\d{2}[A-Z]{2}\d{5})\b/g;     // CIN, passport
  const ice = /\b\d{15}\b/g;                                           // company ICE
  const fix = s => s.replace(phone, "+212 6 00 00 00 00").replace(ident, "X000000").replace(ice, "000000000000000");
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const v = fix(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; }
  document.querySelectorAll("input, textarea").forEach(e => { if (e.value) e.value = fix(e.value); });
}
"""


def totp(secret: str) -> str:
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    d = hmac.new(key, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
    o = d[-1] & 15
    return f"{(struct.unpack('>I', d[o:o + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def fresh_window():
    if int(time.time()) % 30 > 25:
        time.sleep(31 - int(time.time()) % 30)


def webp(png: Path, out_dir: Path, name: str, record: dict):
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    big = out_dir / f"{name}@2x.webp"
    im.save(big, "WEBP", quality=74, method=6)
    small = im.resize((w // 2, h // 2), Image.LANCZOS)
    small.save(out_dir / f"{name}@1x.webp", "WEBP", quality=80, method=6)
    record[name] = {"width": w // 2, "height": h // 2,
                    "bytes_1x": (out_dir / f"{name}@1x.webp").stat().st_size, "bytes_2x": big.stat().st_size}
    png.unlink()


class Shooter:
    def __init__(self, browser, out: Path, tmp: Path):
        self.browser, self.out, self.tmp = browser, out, tmp
        self.record = {}

    def context(self, base, lang, *, phone=False, dark=False, state=None):
        opts = dict(viewport=PHONE if phone else DESKTOP, device_scale_factor=2, locale="ar-MA" if lang == "ar" else "fr-FR",
                    timezone_id="Africa/Casablanca", color_scheme="dark" if dark else "light", reduced_motion="reduce")
        if phone:
            opts.update(is_mobile=True, has_touch=True)
        if state:
            opts["storage_state"] = state
        ctx = self.browser.new_context(**opts)
        host = base.split("//", 1)[1].split("/")[0].split(":")[0]
        ctx.add_cookies([{"name": "maktabi_lang", "value": lang, "domain": host, "path": "/"},
                         {"name": "django_language", "value": lang, "domain": host, "path": "/"}])
        return ctx

    def snap(self, page, name, lang, *, full=False):
        page.wait_for_load_state("networkidle")
        page.evaluate(MASK_JS)
        page.evaluate("document.fonts && document.fonts.ready")
        page.wait_for_timeout(400)
        png = self.tmp / f"{name}-{lang}.png"
        page.screenshot(path=str(png), full_page=full, animations="disabled", caret="hide")
        webp(png, self.out, f"{name}-{lang}", self.record)
        print(f"  {name}-{lang}", flush=True)


def law_login(sh: Shooter, base: str, sessions: dict, state_file: Path):
    ctx = sh.context(base, "fr")
    pg = ctx.new_page()
    pg.goto(base + "/accounts/login/")
    pg.fill("input[name=login]", sessions["owner"]["email"])
    pg.fill("input[name=password]", sessions["owner"]["password"])
    pg.press("input[name=password]", "Enter")
    pg.wait_for_load_state()
    if "/2fa/" in pg.url:
        fresh_window()
        pg.fill("input[name=code]", totp(sessions["owner"]["totp_secret"]))
        pg.press("input[name=code]", "Enter")
        pg.wait_for_load_state()
    if "/accounts/" in pg.url:
        sys.exit(f"Law sign-in failed (still on {pg.url})")
    ctx.storage_state(path=str(state_file))
    ctx.close()


def find_href(pg, base, list_url, text):
    pg.goto(base + list_url)
    pg.wait_for_load_state("networkidle")
    return pg.locator("a", has_text=text).first.get_attribute("href")


def law(sh: Shooter, base: str, sessions: dict, langs, only):
    state = sh.tmp / "law-state.json"
    law_login(sh, base, sessions, state)
    want = lambda n: not only or n in only          # noqa: E731
    for lang in langs:
        ctx = sh.context(base, lang, state=str(state))
        pg = ctx.new_page()
        matter = find_href(pg, base, "/dossiers/?q=Fil", "Fil d'Or SARL — recouvrement")
        if want("law-today"):
            pg.goto(base + "/aujourdhui/")
            sh.snap(pg, "law-today", lang)
        if want("law-matter"):
            pg.goto(base + matter)
            sh.snap(pg, "law-matter", lang)
        if want("law-hearings"):
            pg.goto(base + "/agenda/role/")
            sh.snap(pg, "law-hearings", lang)
        if want("law-editor"):
            title = "مذكرة جوابية" if lang == "ar" else "Mise en demeure — Fil d'Or"
            href = find_href(pg, base, "/redaction/", title)
            pg.goto(base + href)
            pg.wait_for_load_state("networkidle")
            pg.evaluate("window.scrollTo(0, Math.max(0, (document.querySelector('.ed-toolbar, [role=toolbar]') || "
                        "document.body).getBoundingClientRect().top + window.scrollY - 16))")
            sh.snap(pg, "law-editor", lang)
        if want("law-fee-note"):
            pg.goto(base + "/honoraires/encaissements/")
            pg.wait_for_load_state("networkidle")
            notes = pg.locator("a[href*='#paiement']")
            row = pg.locator("tr", has_text="Maroc Textile").locator("a[href*='#paiement']")
            href = (row if row.count() else notes).first.get_attribute("href").split("#")[0]
            pg.goto(base + href)
            sh.snap(pg, "law-fee-note", lang)
        if want("law-payments"):
            pg.goto(base + "/honoraires/encaissements/")
            sh.snap(pg, "law-payments", lang)
        if want("law-ai"):
            pg.goto(base + matter + "onglet/analyse/")
            pg.wait_for_load_state("networkidle")
            row = pg.locator("tr", has_text="العربية" if lang == "ar" else "Français").first
            row.locator("[data-analysis-open]").first.click()
            pg.wait_for_timeout(800)
            sh.snap(pg, "law-ai", lang)
        ctx.close()
        if want("law-dark") and lang == langs[0]:
            ctx = sh.context(base, lang, dark=True, state=str(state))
            pg = ctx.new_page()
            pg.goto(base + "/agenda/role/")
            sh.snap(pg, "law-dark", lang)
            ctx.close()
        if want("law-portal") and sessions.get("portal", {}).get("email"):
            pstate = sh.tmp / "portal-state.json"
            if not pstate.exists():
                portal_login(sh, base, sessions["portal"], pstate)
            ctx = sh.context(base, lang, phone=True, state=str(pstate))
            pg = ctx.new_page()
            pg.goto(base + "/portal/")
            pg.wait_for_load_state("networkidle")
            link = pg.locator("a[href^='/portal/dossier/']").first
            if link.count():
                link.click()
            sh.snap(pg, "law-portal", lang)
            ctx.close()
    (sh.tmp / "portal-state.json").unlink(missing_ok=True)


def portal_login(sh: Shooter, base: str, p: dict, state_file: Path):
    """Once per run: a TOTP code cannot be used twice, so both languages share this signed-in session."""
    ctx = sh.context(base, "fr", phone=True)
    pg = ctx.new_page()
    pg.goto(base + "/portal/connexion/")
    pg.fill("input[name=email]", p["email"])
    pg.fill("input[name=password]", p["password"])
    pg.press("input[name=password]", "Enter")
    pg.wait_for_load_state()
    for _ in range(2):
        if "verification" not in pg.url:
            break
        fresh_window()
        pg.fill("input[name=code]", totp(p["totp_secret"]))
        pg.press("input[name=code]", "Enter")
        pg.wait_for_load_state()
        if "verification" in pg.url:
            time.sleep(31 - int(time.time()) % 30)
    if "connexion" in pg.url or "verification" in pg.url:
        sys.exit(f"Portal sign-in failed (still on {pg.url})")
    ctx.storage_state(path=str(state_file))
    ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--law", help="base URL of the running Law server")
    ap.add_argument("--law-sessions", help="screens-sessions.json written by law_prepare.py")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "assets" / "screens"))
    ap.add_argument("--langs", default="fr,ar")
    ap.add_argument("--only", default="", help="comma-separated screen names (default: all)")
    ap.add_argument("--chrome", default=os.environ.get("CHROME", ""))
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / "maktabi-screens-tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    langs = [x for x in a.langs.split(",") if x]
    only = {x for x in a.only.split(",") if x}
    manifest_path = out / "screens.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    with sync_playwright() as p:
        kw = {"args": ["--no-sandbox", "--font-render-hinting=none"]}
        chrome = a.chrome or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else "")
        if chrome:
            kw["executable_path"] = chrome
        browser = p.chromium.launch(**kw)
        sh = Shooter(browser, out, tmp)
        if a.law:
            law(sh, a.law.rstrip("/"), json.loads(Path(a.law_sessions).read_text()), langs, only)
        browser.close()
    for name, info in sh.record.items():
        base, lang = name.rsplit("-", 1)
        fr, ar = ALT.get(base, ("", ""))
        manifest[name] = dict(info, alt=fr if lang == "fr" else ar)
    manifest_path.write_text(json.dumps(dict(sorted(manifest.items())), ensure_ascii=False, indent=1) + "\n")
    total = sum(v["bytes_1x"] + v["bytes_2x"] for v in manifest.values())
    print(f"{len(sh.record)} screens written to {out} ({total / 1024:.0f} KiB for all sizes)")


if __name__ == "__main__":
    main()
