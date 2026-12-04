#!/usr/bin/env python3
"""Études - application locale (http://127.0.0.1:8766) pour tous les modules.

Lancer : double-clic sur ETUDES.bat (à la racine)   ou : python app.py
N'écoute que sur ce PC ; s'arrête avec « Quitter » ou après 30 min sans page ouverte.
"""
import datetime as dt, hashlib, io, json, os, random, re, secrets, subprocess, sys, threading, time, zipfile
import urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if sys.stdout is None:                                  # lancé par pythonw
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")

import etudes as E
import extraire
import fiche as FI
import labs as L
import pratique as T
from pratique import Erreur, question_json

ICI = Path(__file__).resolve().parent
PORT = int(os.environ.get("ETUDES_PORT") or 8766)
JETON = secrets.token_urlsafe(24)
DERNIER = [time.monotonic()]
TIC = [0.0]                                             # dernier relevé du temps d'étude


def iso(d):
    return d.isoformat() if d else None


# ------------------------------------------------------------------ vues
def resume_module(m, p, cfg, plan):
    d_ex, confirme = E.date_examen(m, cfg)
    b = plan["bilan"].get(m["code"], {})
    r = {"priorite": bool(m.get("priorite")), "code": m["code"], "nom": m.get("nom", m["code"]), "periode": m.get("periode", "?"),
         "professeur": m.get("professeur", "?"), "matiere": m["matiere"], "prof": m["prof"], "etat": m.get("etat", "?"), "effort": m.get("effort", "normal"),
         "strategie": m.get("strategie", "normale"), "examen": iso(d_ex), "examen_nom": E.fdate(d_ex, True),
         "confirme": confirme, "autres": sum(x["matiere"] == m["matiere"] for x in E.toutes()) - 1, "jours": (d_ex - E.auj()).days, "examen_mode": m.get("examen_mode", "?"),
         "examen_format": m.get("examen_format", "?"), "plan_etat": b.get("etat", "ok"),
         "plan_fin": E.fdate(b["fin"]) if b.get("fin") else None, "remarques": m.get("remarques", "")}
    faits = fragiles = sans = labs = labs_ok = 0
    for c in m["chapitres"]:
        e = p["chapitres"].get(c["id"])
        a_quiz = bool(E.contenu(m["code"], c["id"]).get("quiz"))
        sans += not a_quiz
        faits += E.fini(p, c, a_quiz)
        fragiles += E.etat_chapitre(e, a_quiz) == "fragile"
        for cle, _, _ in E.labs_chapitre(c):
            labs += 1
            labs_ok += E.lab_reussi(p, cle)
    r.update(total=len(m["chapitres"]), faits=faits, fragiles=fragiles, sans_contenu=sans,
             reste_min=sum(t["min"] for t in E.taches_module(m, p, cfg)),
             detail=f"{faits}/{len(m['chapitres'])} chapitres finis" + (f" · {labs_ok}/{labs} labs réussis" if labs else ""))
    return r


def seance(p, cfg, plan, mods):
    """La liste du jour est fixée à la première ouverture : elle se raccourcit, elle ne se remplit pas toute seule."""
    j = E.auj().isoformat()
    if p["plan"].get("date") == j and not p["plan"].get("perime"):
        return p["plan"]["items"]
    meme_jour = p["plan"].get("date") == j
    faits = [t for t in p["plan"].get("items", []) if E.tache_faite(p, t)] if meme_jour else []
    coches = p["plan"].get("coches", []) if meme_jour else []
    jour = plan["jours"][0] if plan["jours"] and plan["jours"][0]["date"] == E.auj() else {"items": []}
    items, deja = [], {t["id"] for t in faits}
    cap_rev, m_rev, revs = max(round(E.capacite(E.auj(), cfg) * cfg["part_revision"]), 15), 0, []
    for r in E.revisions(p, mods):
        if m_rev + r["min"] > cap_rev or len(revs) >= 3:
            break
        revs.append(r)
        m_rev += r["min"]
    avec = [r for r in revs if E.contenu(r["module"], r["id"]).get("quiz")]
    if avec and "quiz_melange" not in deja:
        items.append({"id": "quiz_melange", "genre": "quiz_melange", "module": avec[0]["module"], "nom": "Quiz mélangé de révision",
                      "detail": " · ".join(r["titre"] for r in avec), "chapitres": [r["id"] for r in avec],
                      "min": max(8, 5 * len(avec)), "lien": "#/revision", "partiel": False})
    for x in revs:
        if x not in avec and x["id"] not in deja:
            items.append({"id": x["id"], "genre": "relire", "module": x["module"], "nom": "Relire : " + x["titre"], "min": x["min"],
                          "lien": f"#/chapitre/{x['id']}", "partiel": False})
    for t in jour["items"]:
        if t["id"] not in deja:
            items.append({k: t[k] for k in ("id", "module", "nom", "min", "genre", "lien", "partiel")})
    dus = E.labs_dus(p)
    if dus and not any(t["genre"] == "lab_memoire" for t in faits):
        x = dus[0]
        items.append({"id": "memo:" + x["cle"], "genre": "lab_memoire", "module": x["module"], "nom": f"Lab {x['lab']} à refaire de mémoire : {x['titre']}",
                      "min": x["min"], "lien": "#/revision", "partiel": False})
    p["plan"] = {"date": j, "items": faits + items, "coches": coches}
    E.sauver_prog(p)
    return p["plan"]["items"]


def tableau():
    with E.VERROU:
        cfg, p = E.config(), E.charger_prog()
        plan = E.planifier(cfg, p)
        mods = E.modules()
        items = seance(p, cfg, plan, mods)
    resumes = [resume_module(m, p, cfg, plan) for m in mods]
    noms = {m["code"]: m.get("nom", m["code"]) for m in mods}
    noms.update(_RESERVE="Modules P3 (pas encore commencés)", _MEMOS="Tous les modules")
    liste = []
    for t in items:
        lec = p["lecture"].get(t["id"], {})
        liste.append(dict(t, fait=E.tache_faite(p, t), coche=t["id"] in p["plan"].get("coches", []),
                          module_nom="Tous les modules" if t["genre"] == "quiz_melange" else noms.get(t["module"], t["module"]),
                          lues=len(lec.get("lues", [])), sections=lec.get("total", 0)))
    avance = None                                       # séance finie : ce qui viendrait ensuite
    if all(t["fait"] for t in liste):
        ids = {t["id"] for t in liste}
        avance = next((dict(i, module_nom=noms.get(i["module"], i["module"])) for j in plan["jours"] for i in j["items"]
                       if i["genre"] in ("chapitre", "lab", "examen") and (i["id"] not in ids or i["partiel"])), None)
    alertes = []
    manque = E.manque_par_jour(plan, cfg)
    danger = [c for c, b in plan["bilan"].items() if b["etat"] == "danger"]
    if danger:
        alertes.append({"niveau": "rouge", "texte":
                        f"Au rythme réglé, {len(danger)} module(s) ne seront pas prêts à temps. "
                        f"Il manque environ {manque} min par jour. Voir Planning pour les solutions."})
    estimees = [r["nom"] for r in resumes if not r["confirme"]]
    if estimees:
        alertes.append({"niveau": "info", "texte": f"{len(estimees)} date(s) d'examen estimée(s) (1er jour de la session, "
                        "hypothèse prudente). Corrige-les dès que les profs les annoncent : onglet Modules."})
    sans = sum(r.get("sans_contenu", 0) for r in resumes)
    if sans:
        alertes.append({"niveau": "info", "texte": f"{sans} chapitre(s) n'ont pas encore de fiche ni de quiz : "
                        "lis-les dans le support du prof, puis auto-évalue-toi."})
    return {
        "aujourdhui": E.fdate(E.auj(), True), "cap": E.capacite(E.auj(), cfg), "faites_min": minutes_jour(p), "serie": serie(p),
        "seance": liste, "avance": avance, "nb_revisions_total": len(E.revisions(p)) + len(E.labs_dus(p)),
        "nouveau": not mods, "nb_erreurs": len(E.erreurs_dues(p)), "modules": resumes, "alertes": alertes, "a_venir": E.a_venir(),
    }


def minutes_jour(p):
    return round(p["jours"].get(E.auj().isoformat(), 0))


def serie(p):
    """Jours d'étude à la suite (au moins 5 minutes)."""
    ok = lambda d: p["jours"].get(d.isoformat(), 0) >= 5
    n, d = 0, E.auj() if ok(E.auj()) else E.auj() - dt.timedelta(days=1)
    while ok(d):
        n, d = n + 1, d - dt.timedelta(days=1)
    return n


def perimer(p):
    """Réglage changé : la séance du jour est refaite, en gardant ce qui est fait."""
    if p["plan"]:
        p["plan"]["perime"] = True


def modifier(fonction):
    with E.VERROU:
        p = E.charger_prog()
        r = fonction(p)
        E.sauver_prog(p)
    return r if r is not None else {}


def temps_post(s, cid):
    """Temps d'étude réel : l'interface envoie les secondes actives ; deux onglets ouverts ne comptent pas double."""
    t = time.monotonic()
    s = max(0.0, min(float(s), 120.0, t - TIC[0]))
    TIC[0] = t

    def f(p):
        E.ajouter_minutes(p, s / 60)
        if cid and E.chapitre(cid)[1]:
            e = p["lecture"].setdefault(cid, {})
            e["minutes"] = round(e.get("minutes", 0) + s / 60, 2)
        return {"min": minutes_jour(p), "cap": E.capacite(E.auj(), E.config())}
    return modifier(f)


def coche_post(tid, oui):
    def f(p):
        c = p["plan"].setdefault("coches", [])
        if oui and tid not in c:
            c.append(tid)
        elif not oui and tid in c:
            c.remove(tid)
    return modifier(f)


def verifier_chapitre(cid):
    m, c = E.chapitre(cid)
    if not c:
        raise Erreur("Chapitre inconnu.")
    return m, c


def lecture_post(cid, lues, total):
    verifier_chapitre(cid)

    def f(p):
        n = max(0, min(200, int(total)))
        p["lecture"].setdefault(cid, {}).update(lues=sorted({int(i) for i in lues if 0 <= int(i) < n}), total=n)
    return modifier(f)


def note_post(cid, texte):
    verifier_chapitre(cid)

    def f(p):
        if texte.strip():
            p["notes"][cid] = texte[:20000]
        else:
            p["notes"].pop(cid, None)
    return modifier(f)


def rappel_post(cid, oublies):
    m, _ = verifier_chapitre(cid)
    memo = E.contenu(m["code"], cid).get("memo", [])

    def f(p):
        p["rappels"][cid] = {"le": E.auj().isoformat(), "total": len(memo), "oublies": [x for x in memo if x in oublies]}
    return modifier(f)


def progres():
    cfg, p = E.config(), E.charger_prog()
    jours = []
    for k in range(27, -1, -1):
        d = E.auj() - dt.timedelta(days=k)
        jours.append({"date": iso(d), "nom": E.fdate(d), "min": round(p["jours"].get(iso(d), 0)), "cap": E.capacite(d, cfg)})
    dues = {}
    for m, c, q in E.erreurs_dues(p):
        dues[m["code"]] = dues.get(m["code"], 0) + 1
    mods = []
    for m in E.modules():
        ch = [{"id": c["id"], "titre": c["titre"], "etat": E.etat_chapitre(p["chapitres"].get(c["id"]), bool(E.contenu(m["code"], c["id"]).get("quiz"))),
               "maitrise": round(E.maitrise(p["chapitres"].get(c["id"])) * 100), "solidite": round(E.solidite(p["chapitres"].get(c["id"])) * 100)} for c in m["chapitres"]]
        notes = [{"epreuve": k.split(":")[1], "date": d, "note": n} for k, e in p["epreuves"].items() if k.startswith(m["code"] + ":") for d, n in e.get("notes", [])]
        mods.append({"code": m["code"], "nom": m.get("nom", m["code"]), "chapitres": ch, "erreurs": dues.get(m["code"], 0), "notes": sorted(notes, key=lambda x: x["date"])})
    return {"jours": jours, "modules": mods, "serie": serie(p), "total": round(sum(p["jours"].values())), "erreurs": len(p["erreurs"])}


def module_detail(code):
    cfg, p = E.config(), E.charger_prog()
    suivis = E.modules()
    m = next((x for x in suivis + E.toutes() if x["code"] == code), None)
    if not m:
        raise Erreur("Module inconnu.")
    chap = []
    for c in m["chapitres"]:
        e = p["chapitres"].get(c["id"])
        ct = E.contenu(code, c["id"])
        ailleurs = E.appris_ailleurs(p, c["id"])
        chap.append({"connu": ailleurs["professeur"] if ailleurs else None, "id": c["id"], "titre": c["titre"], "partie": c.get("partie", ""), "labs": labs_json(c, p),
                     "fini": E.fini(p, c, bool(ct.get("quiz"))), "nb_quiz": len(ct.get("quiz", [])), "pages": c.get("pages", ""), "minutes": c["minutes"],
                     "poids": c.get("poids", "moyen"), "notions": c.get("notions", []), "lues": len(p["lecture"].get(c["id"], {}).get("lues", [])),
                     "sections": p["lecture"].get(c["id"], {}).get("total", 0), "note": c["id"] in p["notes"], "a_fiche": bool(ct.get("fiche")), "a_quiz": bool(ct.get("quiz")),
                     "etat": E.etat_chapitre(e, bool(ct.get("quiz"))),
                     "maitrise": round(E.maitrise(e) * 100), "solidite": round(E.solidite(e) * 100),
                     "prochaine": E.fdate(dt.date.fromisoformat(e["prochaine"])) if e and e.get("prochaine") else None})
    plan = E.planifier(cfg, p)
    r = resume_module(m, p, cfg, plan)
    r["chapitres"] = chap
    r["sources"] = sources(code)
    r["epreuves"] = T.epreuves([m])[0]["epreuves"]
    r["suivi"] = any(x["code"] == code for x in suivis)
    r["versions"] = [resume_version(x) for x in E.toutes() if x["matiere"] == m["matiere"]]
    r["dossiers"] = E.profil()["dossiers"].get(m["matiere"], [])
    return r


def resume_version(m):
    return {"code": m["code"], "matiere": m["matiere"], "prof": m["prof"], "professeur": m.get("professeur", "?"), "annee": m.get("annee", ""),
            "groupe": m.get("groupe", ""), "remarques": m.get("remarques", ""), "chapitres": len(m["chapitres"]),
            "questions": sum(len(E.contenu(m["code"], c["id"]).get("quiz", [])) for c in m["chapitres"]),
            "labs": sum(len(c.get("labs", [])) for c in m["chapitres"])}


def labs_json(c, p):
    return [{"n": n, "titre": d["titre"], "duree": d["duree_min"], "difficulte": d.get("difficulte", 0),
             "optionnel": bool(d.get("optionnel")), "reussi": E.lab_reussi(p, cle)} for cle, n, d in E.labs_chapitre(c)]


def sources(code):
    f = E.dossier(code) / "extraits" / "index.json"
    if not f.exists():
        return []
    idx = json.loads(f.read_text(encoding="utf-8"))
    out = []
    for cle, v in idx.items():
        if v.get("genre") == "texte" and not v.get("membre"):
            pdf = v["source"].lower().endswith(".pdf")
            out.append({"cle": cle, "nom": Path(v["source"]).name, "pages": v.get("pages"), "pdf": pdf,
                        "url": f"/doc?m={code}&c={urllib.parse.quote(cle)}&t={JETON}" if pdf else None})
    return sorted(out, key=lambda s: s["nom"])


def trouver_doc(code, morceau):
    for s in sources(code):
        if morceau and morceau.lower() in s["nom"].lower():
            return s
    return None


def chapitre_detail(cid):
    m, c = E.chapitre(cid)
    if not c:
        raise Erreur("Chapitre inconnu.")
    p = E.charger_prog()
    ct = E.contenu(m["code"], cid)
    e = p["chapitres"].get(cid, {})
    lec, sections = p["lecture"].get(cid, {}), FI.sections((ct.get("fiche") or "").strip("\n"), m.get("langage", "")) if ct.get("fiche") else []
    ids = [x["id"] for x in m["chapitres"]]
    k = ids.index(cid)
    doc = trouver_doc(m["code"], c.get("doc", ""))
    page = (re.findall(r"\d+", c.get("pages") or "") or ["1"])[0]
    ailleurs = E.appris_ailleurs(p, cid)
    return {"suivi": any(x["code"] == m["code"] for x in E.modules()), "professeur": m.get("professeur", "?"),
            "connu": ailleurs["professeur"] if ailleurs else None,
            "equivalents": [{"id": c2["id"], "titre": c2["titre"], "professeur": m2.get("professeur", "?")} for m2, c2 in E.equivalents(cid)],
            "id": cid, "module": m["code"], "module_nom": m.get("nom", m["code"]), "titre": c["titre"],
            "pages": c.get("pages", ""), "page": page, "minutes": c["minutes"], "poids": c.get("poids", "moyen"),
            "partie": c.get("partie", ""), "langage": m.get("langage", ""), "labs": labs_json(c, p),
            "fini": E.fini(p, c, bool(ct.get("quiz"))), "suite": T.suite(cid), "notions": c.get("notions", []), "fiche": (ct.get("fiche") or "").strip("\n"),
            "sections": sections, "lues": [i for i in lec.get("lues", []) if i < len(sections)], "note": p["notes"].get(cid, ""),
            "rappel": p["rappels"].get(cid), "questions": [q["q"] for q in ct.get("quiz", []) if not q.get("code")][:3],
            "precedent": ids[k - 1] if k else None, "suivant": ids[k + 1] if k + 1 < len(ids) else None, "a_retenir": ct.get("a_retenir", ""), "memo": ct.get("memo", []), "pieges": ct.get("pieges", []),
            "nb_quiz": len(ct.get("quiz", [])), "doc": doc["nom"] if doc else None,
            "doc_url": f"/doc?m={m['code']}&c={urllib.parse.quote(doc['cle'])}&t={JETON}#page={page}" if doc and doc["pdf"] else None,
            "lu": bool(e.get("lu")), "auto": e.get("auto"), "quiz": e.get("quiz", []),
            "etat": E.etat_chapitre(e, bool(ct.get("quiz"))), "maitrise": round(E.maitrise(e) * 100)}


def quiz_get(cid):
    m, c = E.chapitre(cid)
    qs = E.contenu(m["code"], cid).get("quiz", [])
    if not qs:
        raise Erreur("Pas encore de quiz pour ce chapitre.")
    return {"id": cid, "titre": c["titre"], "questions": melange([question_json(q, i, True, m.get("langage", "")) for i, q in enumerate(qs)]),
            "seuil": E.SEUIL}


def melange(x):
    random.shuffle(x)
    return x


def quiz_post(cid, bons, total, reponses):
    m, c = E.chapitre(cid)
    with E.VERROU:
        p = E.charger_prog()
        e = E.noter_quiz(p, cid, bons, total)
        E.noter_reponses(p, reponses)
        T.valider_labs_par_quiz(p, cid, bons / total if total else 0)
        E.sauver_prog(p)
    return {"suite": T.suite(cid), "score": round(bons / total * 100) if total else 0, "reussi": bons / total >= E.SEUIL if total else False,
            "prochaine": E.fdate(dt.date.fromisoformat(e["prochaine"]))}


def lu_post(cid, auto):
    m, c = E.chapitre(cid)
    if int(auto) not in E.AUTO:
        raise Erreur("Auto-évaluation : 1 à 4.")
    with E.VERROU:
        p = E.charger_prog()
        e = E.marquer_lu(p, cid, auto)
        E.sauver_prog(p)
    return {"prochaine": E.fdate(dt.date.fromisoformat(e["prochaine"]))}


def revision_quiz(n=12, par_chapitre=4):
    """Quiz mélangé : les chapitres les plus fragiles d'abord, avec 3 ou 4 questions chacun (une seule question ne prouve rien)."""
    p, mods = E.charger_prog(), {m["code"]: m for m in E.modules()}
    dus = E.labs_dus(p)
    cibles = [(r["id"], r["module"]) for r in E.revisions(p)]
    # chapitre d'un lab à revoir : seulement s'il a déjà été étudié, sinon 4 questions le feraient passer pour appris
    cibles += [(x["chapitre"], x["module"]) for x in dus[1:] if p["chapitres"].get(x["chapitre"], {}).get("lu")]
    cibles = list(dict.fromkeys(cibles))
    titres = {c["id"]: c["titre"] for m in mods.values() for c in m["chapitres"]}
    choisies, chapitres = [], []
    for cid, code in cibles:
        banque = list(E.contenu(code, cid).get("quiz", []))
        if not banque:
            continue
        random.shuffle(banque)
        banque.sort(key=lambda q: E.qid(q) not in p["erreurs"])      # les questions déjà ratées passent devant
        if len(choisies) + min(par_chapitre, len(banque)) > n:
            break
        chapitres.append(titres[cid])
        choisies += [(cid, q, mods[code].get("langage", "")) for q in banque[:par_chapitre]]
    random.shuffle(choisies)
    er = T.erreurs()
    return {"questions": [dict(question_json(q, i, True, lg), chapitre=cid, chapitre_titre=titres[cid]) for i, (cid, q, lg) in enumerate(choisies)],
            "chapitres": chapitres, "restants": len([c for c in cibles if E.contenu(c[1], c[0]).get("quiz")]) - len(chapitres),
            "sans_quiz": [r for r in E.revisions(p) if not E.contenu(r["module"], r["id"]).get("quiz")],
            "labs": dus, "libre": T.libre_choix(), "erreurs": {"dues": er["dues"], "total": er["total"]}}


def revision_post(resultats, reponses):
    """resultats = {chapitre: [bons, total]} : chaque chapitre est noté séparément."""
    with E.VERROU:
        p = E.charger_prog()
        for cid, (bons, total) in resultats.items():
            m, c = E.chapitre(cid)
            if not c or not int(total):
                continue
            score = int(bons) / int(total)
            solide = E.etat_chapitre(p["chapitres"].get(cid), True) == "solide"
            if not (solide and score >= E.SEUIL):        # pas encore dû (venu par un lab) : on ne repousse pas sa date
                E.noter_quiz(p, cid, int(bons), int(total))
            T.valider_labs_par_quiz(p, cid, score)
        E.noter_reponses(p, reponses)
        E.sauver_prog(p)
    return {}


def planning():
    cfg, p = E.config(), E.charger_prog()
    plan = E.planifier(cfg, p)
    noms = {m["code"]: m.get("nom", m["code"]) for m in E.modules()}
    noms.update(_RESERVE="Modules P3 à venir", _MEMOS="Tous les modules")
    jours = []
    for j in plan["jours"]:
        if not j["items"] and j["date"] > E.auj() + dt.timedelta(days=90):
            continue
        jours.append({"date": iso(j["date"]), "nom": E.fdate(j["date"]), "cap": j["cap"],
                      "ferie": j["date"] in cfg["feries"],
                      "items": [dict(i, module_nom=noms.get(i["module"], i["module"])) for i in j["items"]]})
    bilan = [{"code": c, "nom": noms.get(c, c), "etat": b["etat"], "fin": E.fdate(b["fin"], True) if b["fin"] else None,
              "limite": E.fdate(b["limite"], True), "examen": E.fdate(b["examen"][0], True), "confirme": b["examen"][1]}
             for c, b in plan["bilan"].items()]
    return {"jours": jours, "bilan": bilan, "manque": E.manque_par_jour(plan, cfg), "reglages": reglages(cfg),
            "sessions": {"fevrier": E.fdate(cfg["session_fevrier"][0], True), "juin": E.fdate(cfg["session_juin"][0], True),
                         "rattrapage": E.fdate(cfg["rattrapage"][0], True)}}


CLES = {"min_semaine": "Lundi à vendredi", "min_samedi": "Samedi", "min_dimanche": "Dimanche", "min_ferie": "Jours fériés"}


def reglages(cfg=None):
    cfg = cfg or E.config()
    return [{"cle": k, "nom": n, "val": cfg[k]} for k, n in CLES.items()]


def reglages_post(b):
    neuf = {}
    for k in CLES:
        if k in b:
            neuf[k] = int(b[k])
            if not 0 <= neuf[k] <= 600:
                raise Erreur("Minutes par jour : entre 0 et 600.")
    with E.VERROU:
        x = E.profil()
        x["reglages"].update(neuf)
        E.sauver_profil(x)
    modifier(perimer)
    return planning()


def module_post(code, b):
    """Réglages de l'étudiant pour un module : date d'examen, stratégie, dossiers de cours sur son PC. Rien de partagé."""
    m = next((x for x in E.modules() if x["code"] == code), None)
    if not m:
        raise Erreur("Tu ne suis pas cette version du module.")
    with E.VERROU:
        x = E.profil()
        e = x["modules"][m["matiere"]]
        if "examen_date" in b:
            v = (b["examen_date"] or "").strip()
            try:
                e["examen_date"] = dt.date.fromisoformat(v).isoformat() if v else ""
            except ValueError:
                raise Erreur("Date invalide (format AAAA-MM-JJ).")
        if "strategie" in b:
            if b["strategie"] not in ("normale", "rattrapage"):
                raise Erreur("Stratégie inconnue.")
            e["strategie"] = b["strategie"]
        if "effort" in b and b["effort"] in E.EFFORT:
            e["effort"] = b["effort"]
        if "priorite" in b:
            e["priorite"] = bool(b["priorite"])
        for k in ("examen_mode", "examen_format"):
            if k in b:
                e[k] = str(b[k])[:80]
        if "dossiers" in b:
            ds = [str(d).strip().strip('"') for d in b["dossiers"] if str(d).strip()]
            absents = [d for d in ds if not Path(d).is_dir()]
            if absents:
                raise Erreur("Dossier introuvable : " + absents[0])
            x["dossiers"][m["matiere"]] = ds
        E.sauver_profil(x)
    modifier(perimer)
    return module_detail(code)


# ------------------------------------------------------------------ choix des modules et des professeurs
def catalogue():
    x, p, par = E.profil(), E.charger_prog(), {}
    for m in E.toutes():
        e = par.setdefault(m["matiere"], {"matiere": m["matiere"], "nom": m.get("nom", m["matiere"]), "semestre": m.get("semestre", "?"),
                                          "choisi": x["modules"].get(m["matiere"], {}).get("prof"), "versions": []})
        v = resume_version(m)
        v["appris"] = sum(bool(p["chapitres"].get(c["id"], {}).get("quiz")) for c in m["chapitres"])
        v["equivalents"] = sum(bool(E.equivalents(c["id"])) for c in m["chapitres"])
        e["versions"].append(v)
    for e in par.values():                              # version choisie puis disparue du dépôt
        if e["choisi"] and e["choisi"] not in {v["prof"] for v in e["versions"]}:
            e["choisi"] = None
    return {"matieres": sorted(par.values(), key=lambda e: (e["semestre"], e["nom"])), "reglages": reglages(), "a_venir": E.a_venir(),
            "premiere_fois": not x["modules"], "donnees": str(E.DONNEES)}


def catalogue_post(choix):
    """choix = {matiere: prof ou None}. Changer de professeur ou retirer un module n'efface aucun progrès."""
    connus = {(m["matiere"], m["prof"]) for m in E.toutes()}
    with E.VERROU:
        x = E.profil()
        for matiere, prof in choix.items():
            if prof is None:
                if matiere in x["modules"]:
                    x["modules"][matiere]["prof"] = None
            elif (matiere, prof) in connus:
                x["modules"].setdefault(matiere, {})["prof"] = prof
            else:
                raise Erreur("Version inconnue.")
        E.sauver_profil(x)
    modifier(perimer)
    return catalogue()


# ------------------------------------------------------------------ nouveaux documents du PC vers le dépôt partagé
EXT_DOCS = {".pdf", ".docx", ".doc", ".pptx", ".sql", ".java", ".zip", ".txt", ".md"}


def empreinte(f):
    return hashlib.md5(f.read_bytes()).hexdigest()


def nouveaux_docs():
    """Documents des dossiers de cours de l'étudiant qui ne sont ni dans le module, ni déjà écartés."""
    x, out, sans = E.profil(), [], []
    for m in E.modules():
        ds = [Path(d) for d in x["dossiers"].get(m["matiere"], []) if Path(d).is_dir()]
        if not ds:
            sans.append(m.get("nom", m["code"]))
            continue
        vus = {empreinte(f) for f in (m["dossier"] / "ressources").rglob("*") if f.is_file()} | set(x["ignores"])
        for f in sorted({f for d in ds for f in d.rglob("*")}):
            if f.is_file() and f.suffix.lower() in EXT_DOCS and not extraire.HORS_COURS.search(f.name) and f.stat().st_size < 50_000_000:
                h = empreinte(f)
                if h not in vus:
                    vus.add(h)
                    out.append({"module": m["code"], "module_nom": m.get("nom", m["code"]), "professeur": m.get("professeur", "?"), "nom": f.name,
                                "chemin": str(f), "empreinte": h, "mo": round(f.stat().st_size / 1e6, 2)})
    return {"nouveaux": out, "sans_dossier": sans}


def docs_post(action, h):
    d = next((d for d in nouveaux_docs()["nouveaux"] if d["empreinte"] == h), None)
    if not d:
        raise Erreur("Document introuvable : relance la recherche.")
    if action == "ignorer":
        with E.VERROU:
            x = E.profil()
            x["ignores"].append(h)
            E.sauver_profil(x)
    else:
        dest = E.dossier(d["module"]) / "ressources" / d["nom"]
        n = 2
        while dest.exists():
            dest = dest.with_name(f"{Path(d['nom']).stem} ({n}){Path(d['nom']).suffix}")
            n += 1
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(Path(d["chemin"]).read_bytes())
        extraire.traiter_version(E.version(d["module"]), False)
    return nouveaux_docs()


# ------------------------------------------------------------------ mise à jour et données
def git(*a, delai=60):
    try:
        r = subprocess.run(["git", *a], cwd=E.RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=delai,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def infos():
    depot = (E.RACINE / ".git").exists()
    _, v = git("log", "-1", "--format=%cs · %h") if depot else (0, "")
    _, origine = git("remote") if depot else (0, "")
    return {"donnees": str(E.DONNEES), "depot": depot and bool(origine), "version": v}


def maj_post():
    """Récupère la dernière version du dépôt, puis relance l'application. Les données privées ne sont pas concernées."""
    avant = git("rev-parse", "HEAD")[1]
    code, sortie = git("pull", "--ff-only", delai=180)
    if code:
        if "overwritten" in sortie or "Not possible to fast-forward" in sortie or "diverg" in sortie:
            raise Erreur("Tu as des modifications du cours pas encore envoyées : enregistre-les avec Git avant de mettre à jour (voir CONTRIBUER.md).")
        raise Erreur("Mise à jour impossible : " + (sortie.splitlines() or ["erreur inconnue"])[-1][:200])
    if git("rev-parse", "HEAD")[1] == avant:
        return {"change": False}
    subprocess.Popen([sys.executable, str(ICI / "app.py"), "--sans-navigateur", "--attendre"], cwd=ICI)
    threading.Timer(0.4, lambda: os._exit(0)).start()
    return {"change": True}


def ouvrir_donnees():
    E.DONNEES.mkdir(parents=True, exist_ok=True)
    if hasattr(os, "startfile"):
        os.startfile(E.DONNEES)
    return {}


def exporter():
    """Toutes les données privées de l'étudiant dans un zip (changer de PC, garder une copie)."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(E.DONNEES.rglob("*")):
            if f.is_file() and "sauvegardes" not in f.relative_to(E.DONNEES).parts:
                z.write(f, f.relative_to(E.DONNEES))
    return tampon.getvalue()


# ------------------------------------------------------------------ routes
def route(methode, chemin, q, b):
    m = lambda motif: re.fullmatch(motif, chemin)
    if methode == "GET":
        if chemin == "tableau":
            return tableau()
        if x := m(r"module/([A-Z0-9_]+)"):
            return module_detail(x[1])
        if x := m(r"chapitre/([\w.-]+)"):
            return chapitre_detail(x[1])
        if x := m(r"quiz/([\w.-]+)"):
            return quiz_get(x[1])
        if chemin == "revision":
            return revision_quiz()
        if chemin == "planning":
            return planning()
        if x := m(r"lab/([A-Z0-9_]+)/(\d+)"):
            return T.lab_get(x[1], int(x[2]))
        if chemin == "epreuves":
            return T.epreuves()
        if x := m(r"examen/([A-Z0-9_]+)/(\d|qcm|diag)"):
            return T.epreuve_get(x[1], x[2])
        if chemin == "memos":
            return T.memos()
        if chemin == "libre":
            return T.libre(set(q.get("ch", "").split(",")))
        if chemin == "erreurs":
            return T.erreurs()
        if chemin == "recherche":
            return T.recherche(q.get("q", ""))
        if chemin == "progres":
            return progres()
        if chemin == "catalogue":
            return catalogue()
        if chemin == "docs":
            return nouveaux_docs()
        if chemin == "infos":
            return infos()
        if chemin == "env":
            return T.environnement()
    else:
        if x := m(r"quiz/([\w.-]+)"):
            return quiz_post(x[1], int(b["bons"]), int(b["total"]), b.get("reponses", []))
        if x := m(r"lu/([\w.-]+)"):
            return lu_post(x[1], b.get("auto"))
        if chemin == "revision":
            return revision_post(b.get("resultats", {}), b.get("reponses", []))
        if chemin == "reponses":
            return modifier(lambda p: E.noter_reponses(p, b.get("reponses", [])))
        if chemin == "temps":
            return temps_post(b.get("s", 0), b.get("ch"))
        if chemin == "coche":
            return coche_post(str(b["id"]), bool(b.get("oui")))
        if x := m(r"lecture/([\w.-]+)"):
            return lecture_post(x[1], b.get("lues", []), b.get("total", 0))
        if x := m(r"note/([\w.-]+)"):
            return note_post(x[1], str(b.get("texte", "")))
        if x := m(r"rappel/([\w.-]+)"):
            return rappel_post(x[1], b.get("oublies", []))
        if chemin == "reglages":
            return reglages_post(b)
        if x := m(r"module/([A-Z0-9_]+)"):
            return module_post(x[1], b)
        if chemin == "catalogue":
            return catalogue_post(b.get("choix", {}))
        if x := m(r"docs/(ajouter|ignorer)"):
            return docs_post(x[1], b.get("empreinte"))
        if chemin == "maj":
            return maj_post()
        if chemin == "donnees":
            return ouvrir_donnees()
        if x := m(r"lab/([A-Z0-9_]+)/(\d+)/(ouvrir|check|indice|solution|reset)"):
            c, n = x[1], int(x[2])
            return {"ouvrir": lambda: T.lab_ouvrir(c, n), "check": lambda: T.lab_check(c, n, b.get("texte", "")),
                    "indice": lambda: T.lab_indice(c, n), "solution": lambda: T.lab_solution(c, n, b.get("force")),
                    "reset": lambda: T.lab_reset(c, n, bool(b.get("de_memoire")))}[x[3]]()
        if chemin == "ex/save":
            return T.ex_save(b["ref"], b.get("texte", ""))
        if chemin == "ex/run":
            return T.ex_run(b["ref"], b.get("texte", ""))
        if x := m(r"examen/([A-Z0-9_]+)/(\d|qcm|diag)/(start|qcm|rendre)"):
            return {"start": lambda: T.epreuve_start(x[1], x[2]), "qcm": lambda: T.epreuve_qcm(x[1], x[2], b.get("bons", [])),
                    "rendre": lambda: T.epreuve_rendre(x[1], x[2])}[x[3]]()
        if chemin == "quitter":
            threading.Timer(0.3, lambda: os._exit(0)).start()
            return {}
    raise Erreur("Adresse inconnue.")


class Serveur(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _envoyer(self, code, corps, typ="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def _traiter(self, methode):
        DERNIER[0] = time.monotonic()
        chemin, _, qs = self.path.partition("?")
        if (self.headers.get("Host") or "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self._envoyer(403, b"{}")
        q = dict(x.split("=", 1) for x in qs.split("&") if "=" in x)
        q = {k: urllib.parse.unquote(v) for k, v in q.items()}
        if chemin == "/ping":
            return self._envoyer(200, b"etudes", "text/plain")
        if chemin == "/" and methode == "GET":
            page = (ICI / "app.html").read_text(encoding="utf-8").replace("__JETON__", JETON)
            return self._envoyer(200, page.encode("utf-8"), "text/html; charset=utf-8")
        if chemin == "/doc" and q.get("t") == JETON:        # PDF du prof, seulement ceux de l'index
            racine = E.dossier(q.get("m", ""))
            idx = racine / "extraits" / "index.json"
            if idx.exists():
                v = json.loads(idx.read_text(encoding="utf-8")).get(q.get("c", ""))
                doc = (racine / v["source"]).resolve() if v else None
                if doc and doc.suffix.lower() == ".pdf" and not v.get("membre") and doc.is_relative_to(racine.resolve()) and doc.exists():
                    return self._envoyer(200, doc.read_bytes(), "application/pdf")
            return self._envoyer(404, b"{}")
        if chemin == "/export" and q.get("t") == JETON:
            self.send_response(200)
            corps = exporter()
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="etudes_mes_donnees_{E.auj().isoformat()}.zip"')
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            return self.wfile.write(corps)
        if not chemin.startswith("/api/") or self.headers.get("X-ETUDES") != JETON:
            return self._envoyer(403, b'{"erreur": "Session expir\\u00e9e : recharge la page (F5)."}')
        b = {}
        if methode == "POST":
            brut = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            b = json.loads(brut.decode("utf-8")) if brut else {}
        try:
            data = {} if chemin == "/api/battement" else route(methode, chemin[5:], q, b)
        except (Erreur, L.ErreurLab) as e:
            data = {"erreur": str(e)}
        except L.Verrou:
            data = {"erreur": "Une autre session bloque les données (verrou). Dans SQL Developer, fais COMMIT ou ROLLBACK, puis recommence."}
        except L.ErreurBase as e:
            data = {"erreur": "Oracle : " + str(e).splitlines()[0]}
        except Exception as e:
            data = {"erreur": f"{type(e).__name__} : {e}"}
        self._envoyer(200, json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"))

    def do_GET(self):
        self._traiter("GET")

    def do_POST(self):
        self._traiter("POST")


def deja_lance():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/ping", timeout=1) as r:
            return r.read() == b"etudes"
    except Exception:
        return False


def veilleur():
    while True:
        time.sleep(30)
        if time.monotonic() - DERNIER[0] > 30 * 60:
            os._exit(0)


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}/"
    if "--attendre" in sys.argv:                          # relance après une mise à jour : l'ancien programme se ferme
        for _ in range(40):
            if not deja_lance():
                break
            time.sleep(0.25)
    if deja_lance():
        webbrowser.open(url)
        sys.exit(0)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Serveur)
    threading.Thread(target=veilleur, daemon=True).start()
    if "--sans-navigateur" not in sys.argv:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
