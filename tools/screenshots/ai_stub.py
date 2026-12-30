"""
« Analyse IA du dossier » for the screenshots, with a STUBBED provider.

The firm's AI settings get a fake key (never valid, never sent: the HTTP transport of the application is replaced
in this process by a function that returns the invented answers below). The analysis is then made through the
application's own pages (selection → preview → send), so it is stored, sealed and displayed exactly as a real one.
"""
from __future__ import annotations

import json
from unittest import mock

MATTER_TITLE = "Maroc Textile c/ Fil d'Or SARL — recouvrement de créances"

FR = {
    "summary": "Le client réclame le paiement de factures de fils et teintures restées impayées. Le tribunal de "
               "commerce a fait droit à la demande en première instance ; l'adversaire a fait appel.",
    "procedural_position": "Appel pendant devant la cour d'appel de commerce ; conclusions du client déposées.",
    "parties": [{"name": "Le client", "role": "demandeur, intimé en appel", "claims": "Paiement des factures, intérêts",
                 "sources": ["F"]},
                {"name": "L'adversaire", "role": "défendeur, appelant", "claims": "Contestation de la qualité livrée",
                 "sources": ["F"]}],
    "timeline": [{"date": "2026-01-15", "event": "Saisine du tribunal de commerce", "sources": ["F"]},
                 {"date": "2026-05-28", "event": "Jugement favorable au client", "sources": ["F"]},
                 {"date": "2026-06-20", "event": "Déclaration d'appel de l'adversaire", "sources": ["F"]}],
    "strengths": [{"point": "Factures acceptées sans réserve et bons de livraison signés", "sources": ["F"]},
                  {"point": "Jugement de première instance motivé", "sources": ["F"]}],
    "weaknesses": [{"point": "Aucune expertise sur la qualité des fils livrés", "sources": ["F"]}],
    "missing": [{"item": "Relevé de compte certifié", "why": "chiffrer les intérêts à la date de l'audience",
                 "sources": []}],
    "next_steps": [{"action": "Répondre aux conclusions de l'appelant", "priority": "high", "sources": ["F"]},
                   {"action": "Préparer la demande d'exécution provisoire", "priority": "medium", "sources": ["F"]}],
    "client_questions": [{"question": "Avez-vous reçu une réclamation écrite sur la qualité avant l'action ?",
                          "sources": ["F"]}],
}

AR = {
    "summary": "يطالب الموكل بأداء فواتير خيوط وأصباغ ظلت غير مؤداة. قضت المحكمة التجارية لفائدته ابتدائياً، "
               "واستأنف الخصم الحكم.",
    "procedural_position": "الاستئناف جارٍ أمام محكمة الاستئناف التجارية؛ أودعت مذكرات الموكل.",
    "parties": [{"name": "الموكل", "role": "مدعٍ، مستأنف عليه", "claims": "أداء الفواتير والفوائد", "sources": ["F"]},
                {"name": "الخصم", "role": "مدعى عليه، مستأنف", "claims": "المنازعة في جودة البضاعة", "sources": ["F"]}],
    "timeline": [{"date": "2026-01-15", "event": "رفع الدعوى أمام المحكمة التجارية", "sources": ["F"]},
                 {"date": "2026-05-28", "event": "حكم لفائدة الموكل", "sources": ["F"]},
                 {"date": "2026-06-20", "event": "تصريح الخصم بالاستئناف", "sources": ["F"]}],
    "strengths": [{"point": "فواتير مقبولة دون تحفظ وأذون تسليم موقعة", "sources": ["F"]},
                  {"point": "حكم ابتدائي معلل", "sources": ["F"]}],
    "weaknesses": [{"point": "لا توجد خبرة حول جودة الخيوط المسلمة", "sources": ["F"]}],
    "missing": [{"item": "كشف حساب مصادق عليه", "why": "لاحتساب الفوائد في تاريخ الجلسة", "sources": []}],
    "next_steps": [{"action": "الرد على مذكرات المستأنف", "priority": "high", "sources": ["F"]},
                   {"action": "إعداد طلب التنفيذ المعجل", "priority": "medium", "sources": ["F"]}],
    "client_questions": [{"question": "هل توصلتم بشكاية مكتوبة حول الجودة قبل رفع الدعوى؟", "sources": ["F"]}],
}


def _with_risks(obj, refs):
    risks = [{"ref": r, "risk": ("high" if i == 0 else "medium"), "comment": ""} for i, r in
             enumerate(k for k in refs if k[:1] in "DH")]
    return dict(obj, deadline_risks=risks[:4])


def save_demo_analysis():
    from django.test import Client as HttpClient
    from django.test.utils import setup_test_environment
    from maktabi.accounts.models import Membership
    from maktabi.ai import services
    from maktabi.ai.models import AISettings, MatterAnalysis
    from maktabi.core.crypto import encrypt_secret
    from maktabi.core.models import Firm
    from maktabi.matters.models import Matter

    setup_test_environment()            # gives access to the rendered context (digest, nonce) of the preview
    firm = Firm.objects.get()
    owner = Membership.objects.get(firm=firm, role="owner").user
    s, _ = AISettings.objects.get_or_create(firm=firm)
    if not s.enabled:
        s.enabled, s.provider = True, "anthropic"
        s.anthropic_key_enc = encrypt_secret("sk-ant-demo-not-a-real-key", firm.uid)
        s.save()
    m = Matter.objects.get(firm=firm, title=MATTER_TITLE)
    if MatterAnalysis.objects.filter(firm=firm, matter=m, status=MatterAnalysis.DONE).count() >= 2:
        return
    c = HttpClient(HTTP_HOST="127.0.0.1", REMOTE_ADDR="127.0.0.1", HTTP_USER_AGENT="Maktabi screenshots")
    c.force_login(owner)
    url = f"/dossiers/{m.uid}/analyse-ia/nouvelle/"
    for lang, obj in (("ar", AR), ("fr", FR)):
        r = c.post(url, {"step": "preview", "language": lang, "pseudo": "1"})
        assert r.status_code == 200 and r.context["step"] == "preview", r.status_code
        refs = list(r.context["material"].refs)
        answer = json.dumps(_with_risks(obj, refs), ensure_ascii=False)
        fake = {"content": [{"type": "text", "text": answer}]}
        with mock.patch.object(services, "_transport", return_value=fake) as t:
            r2 = c.post(url, {"step": "send", "language": lang, "pseudo": "1", "digest": r.context["digest"],
                              "nonce": r.context["nonce"]})
        assert r2.status_code == 302, r2.status_code
        assert t.called
    print("AI analyses stored (stubbed provider, nothing sent)")
