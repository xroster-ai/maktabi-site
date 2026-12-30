#!/usr/bin/env python3
"""
Prepare a throw-away Maktabi Law data folder for the website screenshots.

Run with the Law server's Python, from anywhere:
    MAKTABI_DATA=/tmp/x python law_prepare.py --src /path/to/maktabi-source

1. If the folder has no firm yet: `maktabi.py setup` (invented firm « Cabinet Benali », invented owner).
2. Creates the first client « Atlas Distribution SARL » and its matter (seed_demo.py expects them).
3. Runs the source's own tools/seed_demo.py (invented demo data, through the application's views).
4. Enrols the owner's second factor and writes the sign-in details (invented) to <data>/screens-sessions.json
   for the capture script, which signs in through the real pages.
5. Stores one invented « Analyse IA du dossier » through the application's own save function, with a
   stubbed provider: no request leaves this computer.

Everything here is invented. Never point MAKTABI_DATA at a real firm's folder.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

OWNER_EMAIL = "karim@benali-avocats.ma"
OWNER_PASSWORD = "Demo-Owner-Pass-2026!"
PASSPHRASE = "phrase de recuperation de demonstration"


def sh(cmd, env):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, env=env, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    a = ap.parse_args()
    src = Path(a.src).resolve()
    data = Path(os.environ["MAKTABI_DATA"]).resolve()
    if data == (Path.home() / "Maktabi").resolve():
        sys.exit("Refusing the default ~/Maktabi folder.")
    env = dict(os.environ, MAKTABI_OWNER_PASSWORD=OWNER_PASSWORD, MAKTABI_PASSPHRASE=PASSPHRASE,
               MAKTABI_HOME_OVERRIDE=str(data.parent), PYTHONUNBUFFERED="1")
    vault = data.parent / "vault"
    vault.mkdir(parents=True, exist_ok=True)
    if not (data / "db").exists() or not any((data / "db").iterdir()):
        sh([sys.executable, src / "maktabi.py", "setup", "--firm", "Cabinet Benali", "--owner-email", OWNER_EMAIL,
            "--owner-name", "Me Karim Benali", "--folder", vault, "--brand-name", "Cabinet Benali",
            "--tagline", "Avocats au barreau de Casablanca"], env)
    sys.path.insert(0, str(src))
    os.environ.update(env)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "maktabi.settings")
    os.environ.setdefault("MAKTABI_JOBS_INLINE", "1")
    import django
    django.setup()
    sessions = make_sessions(data)          # first: without a second factor every owner page redirects to enrolment
    (data / "screens-sessions.json").write_text(json.dumps(sessions, indent=1))
    first_client_and_matter()
    sh([sys.executable, src / "tools" / "seed_demo.py"], env)
    sessions = make_sessions(data)
    ai_analysis()
    (data / "screens-sessions.json").write_text(json.dumps(sessions, indent=1))
    print("prepared:", data)


def http(user=None):
    from django.test import Client as HttpClient
    c = HttpClient(HTTP_HOST="127.0.0.1", REMOTE_ADDR="127.0.0.1", HTTP_USER_AGENT="Maktabi screenshots")
    if user is not None:
        c.force_login(user)
    return c


def first_client_and_matter():
    from maktabi.accounts.models import Membership
    from maktabi.clients.models import Client
    from maktabi.core.models import Firm
    from maktabi.matters.models import Matter
    firm = Firm.objects.get()
    owner = Membership.objects.get(firm=firm, role="owner").user
    c = http(owner)
    c.get("/comptabilite/")              # opening the accounting once creates the bank, CARPA and cash accounts
    c.get("/comptabilite/tresorerie/")
    if not Client.objects.filter(firm=firm, name__startswith="Atlas Distribution").exists():
        r = c.post("/clients/nouveau/", {
            "kind": "company", "name": "Atlas Distribution SARL", "name_ar": "أطلس للتوزيع ش.م.م", "legal_form": "SARL",
            "ice": "000000000000001", "rc": "100001", "rep_name": "Samir Kabbaj", "rep_role": "Gérant",
            "phone": "+212 522 00 00 01", "email": "direction@atlas-distribution.ma", "city": "Casablanca",
            "language": "fr", "assigned_counselor": owner.pk, "conflict_decision": "no_conflict"})
        assert r.status_code == 302, r.content[:2000]
    atlas = Client.objects.get(firm=firm, name__startswith="Atlas Distribution")
    if not Matter.objects.filter(firm=firm).exists():
        r = c.post("/dossiers/nouveau/", {
            "title": "Atlas Distribution c/ Sud Logistique — factures impayées", "client": atlas.pk, "kind": "commercial",
            "responsible": owner.pk, "opened_on": "2026-03-02", "conflict_decision": "no_conflict",
            "description": "Recouvrement de 412 000 MAD de livraisons impayées ; mise en demeure restée sans effet.",
            "adverse": "Sud Logistique SARL"})
        assert r.status_code == 302, r.content[:2000]
        m = Matter.objects.get(firm=firm)
        from maktabi.courts import courts
        court = courts.get("TC-296")
        r = c.post(f"/dossiers/{m.uid}/procedures/ajouter/", {
            "degree": "first_instance", "court_code": "TC-296", "court_name": court["name_fr"] if court else "TC-296",
            "case_number": "2290/8202/2026", "chamber": "Chambre 2", "judge": "M. Lahlou", "filed_on": "2026-04-06",
            "judgment_date": "", "stage_team": [owner.pk]})
        assert r.status_code == 302, r.content[:2000]


def make_sessions(data: Path) -> dict:
    """The owner's second factor (TOTP), enrolled with allauth's own functions, and the portal account's
    credentials from seed_demo: the capture script signs in through the real sign-in pages with them."""
    from allauth.mfa.models import Authenticator
    from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
    from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
    from maktabi.accounts.models import Membership
    from maktabi.core.models import Firm
    firm = Firm.objects.get()
    owner = Membership.objects.get(firm=firm, role="owner").user
    f = data / "screens-sessions.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    secret = (old.get("owner") or {}).get("totp_secret")
    if not Authenticator.objects.filter(user=owner, type=Authenticator.Type.TOTP).exists():
        secret = generate_totp_secret()
        TOTP.activate(owner, secret)
        RecoveryCodes.activate(owner)
    cf = data / "logs" / "seed-demo-credentials.json"
    p = (json.loads(cf.read_text()) if cf.exists() else {}).get("portal") or {}
    return {"owner": {"email": owner.email, "password": OWNER_PASSWORD, "totp_secret": secret},
            "portal": {"email": p.get("email", ""), "password": p.get("password", ""), "totp_secret": p.get("totp_secret", "")}}


def ai_analysis():
    """One saved « Analyse IA du dossier », produced by a stubbed provider (no network)."""
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    import ai_stub
    try:
        ai_stub.save_demo_analysis()
    except Exception as exc:  # the screenshot of the AI tab is skipped if this version saves analyses differently
        import traceback
        traceback.print_exc()
        print("AI analysis not stored:", exc)


if __name__ == "__main__":
    main()
