"""Pratique, pour tous les modules : labs corrigés, examens blancs, diagnostic, mémos, entraînement libre, environnement.

Progrès (plateforme/progres.json) :
  labs["BDA:7"]       essais, indices, minutes, reussi_le, revisions, a_refaire, solution_vue
  epreuves["BDA:1"]   examen écrit 1 ; "BDA:diag" diagnostic ; "POO:qcm" examen mélangé tiré des quiz du module
"""
import os, random, re, subprocess, sys, textwrap, threading, time

import etudes as E
import fiche as FI
import labs as L

ORACLE = threading.Lock()              # une seule exécution Oracle à la fois
NB_QCM, MIN_QCM = 20, 30               # examen mélangé : 20 questions, 30 minutes


class Erreur(Exception):
    pass


def question_json(q, idx=0, melange=True, langage=""):
    """melange : True, False, ou un texte (même ordre à chaque rechargement). « Je ne sais pas » reste en dernier."""
    ordre = list(range(len(q["choix"])))
    fixe = [ordre.pop()] if q["choix"][-1].startswith("Je ne sais pas") else []
    if melange:
        (random if melange is True else random.Random(melange)).shuffle(ordre)
    ordre += fixe
    return {"i": idx, "id": E.qid(q), "q": q["q"], "code": q.get("code", "").strip("\n"), "choix": [q["choix"][k] for k in ordre],
            "bonne": ordre.index(q["bonne"] - 1), "expl": q.get("expl", ""), "genre": q.get("genre", ""), "langage": langage}


# ------------------------------------------------------------------ éditeur et correction
def lab_de(ref):
    """lab-BDA-3 | exam-BDA-1-0 | diag-BDA-0"""
    k = ref.split("-")
    try:
        if k[0] == "lab":
            return L.lab(k[1], int(k[2]))
        if k[0] == "exam":
            return L.examen(k[1], k[2])["labs"][int(k[3])]
        if k[0] == "diag":
            return L.diagnostic(k[1])["labs"][int(k[2])]
    except (IndexError, ValueError):
        pass
    raise Erreur("Exercice inconnu.")


def fichier_texte(lab):
    return lab.reponse if lab.style == "script" else lab.perso / f"objets_{lab.id}.sql"


def lire_texte(lab):
    f = fichier_texte(lab)
    if f.exists():
        return f.read_text(encoding="utf-8-sig")
    return lab.d.get("gabarit", "").lstrip("\n") if lab.style == "script" else ""


def ecrire_texte(lab, texte):
    lab.perso.mkdir(parents=True, exist_ok=True)
    fichier_texte(lab).write_text(texte.replace("\r\n", "\n"), encoding="utf-8")


def assurer_schema(lab, reset=False):
    sc = L.sys_conn()
    try:
        if reset or not L.schema_existe(sc, lab.schema):
            L.supprimer_schema(sc, lab.schema)
            L.creer_schema(sc, lab.schema)
            c = L.lab_conn(lab.schema)
            try:
                L.construire(c, lab)
            finally:
                c.close()
    finally:
        sc.close()


def info_lab(lab, ref):
    d = lab.d
    return {"ref": ref, "id": lab.id, "titre": lab.titre, "style": lab.style, "schema": lab.schema, "mdp": L.mdp(lab.schema),
            "enonce": textwrap.dedent(d["enonce"]).strip("\n"), "pages": d.get("pages", ""),
            "difficulte": d.get("difficulte", 0), "duree": d.get("duree_min", 0), "notions": d.get("notions", []),
            "nb_indices": len(d.get("indices", [])), "texte": lire_texte(lab), "optionnel": bool(d.get("optionnel")),
            "relire": d.get("relire", "")}


def executer(lab, texte):
    """Essai libre : exécute le code de l'éditeur dans le schéma et rend affichage, résultats, erreurs."""
    assurer_schema(lab)
    conn = L.lab_conn(lab.schema)
    try:
        entrees = None
        if lab.style == "script":
            L.construire(conn, lab)
            cas = lab.cas[0]
            entrees = cas.get("entrees")
            if cas.get("avant"):
                L.executer_script(conn, cas["avant"], strict=True)
                conn.commit()
            res = L.executer_script(conn, texte, entrees)
        else:
            res = L.executer_script(conn, texte)
            conn.commit()
        return {"nb": res.nb, "sortie": res.sortie[:400], "entrees": entrees,
                "erreurs": [{"code": c, "msg": m, "ou": o} for c, m, o in res.erreurs],
                "requetes": [{"q": q, "lignes": [[L.aff(L.norm(v)) for v in r] for r in rows[:200]], "total": len(rows)}
                             for q, rows in sorted(res.requetes.items())]}
    finally:
        try:
            conn.close()
        except Exception:
            pass


def resultats_json(res):
    return [{"cas": i, "nom": cas.get("nom", ""), "cache": bool(cas.get("cache")), "titre": c.get("titre", c["type"]),
             "ok": bool(ok), "detail": det if not ok else "", "msg": c.get("msg", "") if not ok else ""}
            for i, cas, c, ok, det in res]


def corriger(lab, texte):
    ecrire_texte(lab, texte)
    with ORACLE:
        assurer_schema(lab)
        execution = executer(lab, texte) if lab.style == "objets" and texte.strip() else None
        try:
            return L.corriger(lab), execution
        except RuntimeError as e:
            raise Erreur(f"Correction impossible : {e}")


def ex_save(ref, texte):
    ecrire_texte(lab_de(ref), texte)
    return {}


def ex_run(ref, texte):
    lab = lab_de(ref)
    ecrire_texte(lab, texte)
    with ORACLE:
        return executer(lab, texte)


# ------------------------------------------------------------------ labs
def etat_lab(p, cle):
    return p["labs"].setdefault(cle, {"essais": 0, "indices": 0, "minutes": 0})


def lab_get(code, n):
    lab, p = L.lab(code, n), E.charger_prog()
    m, c = E.chapitre_du_lab(code, n)
    e = p["labs"].get(f"{code}:{n}", {})
    x = info_lab(lab, f"lab-{code}-{n}")
    x.update({"module": code, "chapitre": c["id"] if c else None, "chapitre_titre": c["titre"] if c else "",
              "reussi": bool(e.get("reussi_le")), "essais": e.get("essais", 0), "a_refaire": bool(e.get("a_refaire")),
              "langage": "sql", "indices": lab.d.get("indices", [])[:e.get("indices", 0)]})
    return x


def lab_ouvrir(code, n):
    with E.VERROU:
        p = E.charger_prog()
        etat_lab(p, f"{code}:{n}")["session"] = time.time()          # chronomètre
        E.sauver_prog(p)
    return {}


def lab_check(code, n, texte):
    lab = L.lab(code, n)
    res, execution = corriger(lab, texte)
    reussi = bool(res) and all(r[3] for r in res)
    with E.VERROU:
        p = E.charger_prog()
        e = etat_lab(p, f"{code}:{n}")
        e["essais"] += 1
        if e.get("session"):
            mn = min(90, (time.time() - e["session"]) / 60)
            e["minutes"] = round(e.get("minutes", 0) + mn, 1)
        e["session"] = time.time()
        if reussi:
            if not e.get("reussi_le"):
                e["reussi_le"], e["revisions"] = E.auj().isoformat(), []
            elif e.get("a_refaire"):
                e.setdefault("revisions", []).append(E.auj().isoformat())
                e.pop("solution_vue", None)
            e.pop("a_refaire", None)
        E.sauver_prog(p)
    _, c = E.chapitre_du_lab(code, n)
    return {"reussi": reussi, "resultats": resultats_json(res), "execution": execution, "essais": e["essais"],
            "suite": suite(c["id"]) if reussi and c else None, "relire": lab.d.get("relire", "")}


def suite(cid):
    """Prochaine chose à faire : le reste du chapitre, puis la séance du jour, puis le premier chapitre non fini."""
    m, c = E.chapitre(cid)
    p = E.charger_prog()
    for x in [c] + m["chapitres"]:
        if x is not c and p["plan"].get("date") == E.auj().isoformat():
            reste = [t for t in p["plan"].get("items", []) if not E.tache_faite(p, t)]
            if reste:
                return {"lien": reste[0]["lien"], "texte": f"Suite de ta séance : {reste[0]['nom'][:50]}", "seance": True}
            return {"lien": "#/", "texte": "Séance du jour terminée", "seance": True}
        a_quiz = bool(E.contenu(m["code"], x["id"]).get("quiz"))
        if not E.acquis(p["chapitres"].get(x["id"]), a_quiz):
            if x is c and a_quiz:
                return {"lien": f"#/quiz/{cid}", "texte": "Passer le quiz du chapitre"}
            return {"lien": f"#/chapitre/{x['id']}", "texte": f"Chapitre suivant : {x['titre'][:50]}"}
        for cle, n, d in E.labs_chapitre(x):
            if not E.lab_reussi(p, cle) and not d.get("optionnel"):
                return {"lien": f"#/lab/{m['code']}/{n}", "texte": f"Faire le lab {n}"}
    return {"lien": "#/", "texte": "Module terminé : retour à aujourd'hui"}


def lab_indice(code, n):
    lab = L.lab(code, n)
    indices = lab.d.get("indices", [])
    with E.VERROU:
        p = E.charger_prog()
        e = etat_lab(p, f"{code}:{n}")
        e["indices"] = min(e.get("indices", 0) + 1, len(indices))
        E.sauver_prog(p)
    return {"indices": indices[:e["indices"]], "relire": lab.d.get("relire", "")}


def lab_solution(code, n, force):
    lab = L.lab(code, n)
    with E.VERROU:
        p = E.charger_prog()
        e = etat_lab(p, f"{code}:{n}")
        if not e.get("reussi_le"):
            if e.get("essais", 0) < 2 and not force:
                return {"refus": True, "essais": e.get("essais", 0)}
            e["solution_vue"] = True
            E.sauver_prog(p)
    return {"solution": lab.d["solution"].strip("\n"), "avant_reussite": not e.get("reussi_le")}


def lab_reset(code, n, de_memoire=False):
    lab = L.lab(code, n)
    with ORACLE:
        assurer_schema(lab, reset=True)
    f = fichier_texte(lab)
    if f.exists():
        f.replace(lab.perso / "reponse_precedente.sql")
    with E.VERROU:
        p = E.charger_prog()
        e = etat_lab(p, f"{code}:{n}")
        e["session"] = time.time()
        if de_memoire:
            e["a_refaire"] = True
        E.sauver_prog(p)
    return {}


def valider_labs_par_quiz(p, cid, score):
    """Quiz du chapitre réussi en révision : ses labs dus sont validés pour ce passage, sauf celui à refaire aujourd'hui."""
    if score < E.SEUIL:
        return
    for x in E.labs_dus(p)[1:]:
        if x["chapitre"] == cid and not x["solution_vue"]:
            p["labs"][x["cle"]].setdefault("revisions", []).append(E.auj().isoformat())


# ------------------------------------------------------------------ examens blancs et diagnostic
def questions_module(m):
    return [(c, i, q) for c in m["chapitres"] for i, q in enumerate(E.contenu(m["code"], c["id"]).get("quiz", []))]


def module(code):
    m = next((x for x in E.modules() + E.toutes() if x["code"] == code), None)
    if not m:
        raise Erreur("Module inconnu.")
    return m


def epreuves(mods=None):
    p, out = E.charger_prog(), []
    for m in mods or E.modules():
        code, liste = m["code"], []

        def ajoute(n, titre, detail, duree):
            e = p["epreuves"].get(f"{code}:{n}", {})
            liste.append({"n": n, "titre": titre, "detail": detail, "duree": duree, "note": e.get("note"),
                          "notes": e.get("notes", []), "rendu": bool(e.get("rendu")), "commence": bool(e.get("debut"))})
        for f in sorted((E.dossier(code) / "examens").glob("exam*.toml")):
            x = E.lire_toml(f)
            ajoute(f.stem[4:], f"Examen blanc {f.stem[4:]}", f"{len(x['questions'])} questions et {len(x['exercices'])} exercices de code", x["duree_min"])
        nb = len(questions_module(m))
        if nb >= 10:
            ajoute("qcm", "Examen blanc mélangé", f"{min(NB_QCM, nb)} questions tirées de tout le module, différentes à chaque fois", MIN_QCM)
        f = E.dossier(code) / "diagnostic" / "diagnostic.toml"
        if f.exists():
            x = E.lire_toml(f)
            ajoute("diag", "Diagnostic de placement", f"{len(x['questions'])} questions et {len(x['exercices'])} petits exercices, pour savoir où aller vite", x["duree_min"])
        out.append({"code": code, "nom": m.get("nom", code), "epreuves": liste})
    return out


def sujet(code, n, et):
    """(titre, durée, [(question, chapitre)], [exercices], données)"""
    m = module(code)
    if n == "qcm":
        chap = {c["id"]: c for c in m["chapitres"]}
        qs = []
        for cid, i in et.get("sel", []):
            banque = E.contenu(code, cid).get("quiz", [])
            if cid in chap and i < len(banque):
                qs.append((banque[i], chap[cid]))
        return "Tous les chapitres mélangés", MIN_QCM, qs, [], {}
    d = L.diagnostic(code) if n == "diag" else L.examen(code, n)
    return d["titre"], d["duree_min"], [(q, None) for q in d["questions"]], d["labs"], d


def tirer(m):
    """Questions au hasard, en favorisant les chapitres à poids fort et en couvrant un maximum de chapitres."""
    poids = {"fort": 3, "moyen": 2, "faible": 1}
    vus, notes = {}, []
    banque = questions_module(m)
    random.shuffle(banque)
    for c, i, q in banque:
        vus[c["id"]] = vus.get(c["id"], 0) + 1
        notes.append((vus[c["id"]] / poids.get(c.get("poids", "moyen"), 2), random.random(), c["id"], i))
    sel = [[cid, i] for _, _, cid, i in sorted(notes)[:NB_QCM]]
    random.shuffle(sel)
    return sel


def epreuve_get(code, n):
    p = E.charger_prog()
    et = p["epreuves"].get(f"{code}:{n}", {})
    titre, duree, qs, exos, _ = sujet(code, n, et)
    m = module(code)
    commence = bool(et.get("debut"))
    out = {"module": code, "module_nom": m.get("nom", code), "n": n, "titre": titre, "duree_min": duree, "commence": commence,
           "rendu": bool(et.get("rendu")), "note": et.get("note"), "qcm_fait": "bons" in et, "notes": et.get("notes", []),
           "nb_questions": len(qs) or min(NB_QCM, len(questions_module(m))), "nb_exercices": len(exos)}
    if commence:
        out["ecoule_s"] = round(time.time() - et["debut"])
        out["questions"] = [] if out["qcm_fait"] else [
            question_json(q, i, f"{et['debut']}-{i}", m.get("langage", "")) for i, (q, _) in enumerate(qs)]
        out["exercices"] = []
        for i, lab in enumerate(exos):
            x = info_lab(lab, f"diag-{code}-{i}" if n == "diag" else f"exam-{code}-{n}-{i}")
            x["points"] = sujet_points(code, n, i)
            out["exercices"].append(x)
    return out


def sujet_points(code, n, i):
    return None if n == "diag" else E.lire_toml(E.dossier(code) / "examens" / f"exam{n}.toml")["exercices"][i].get("points")


def epreuve_start(code, n):
    m = module(code)
    exos = [] if n == "qcm" else sujet(code, n, {})[3]
    if exos:
        with ORACLE:
            for lab in exos:
                assurer_schema(lab, reset=True)
        for lab in exos:                       # l'ancienne copie est gardée, pas effacée
            f = fichier_texte(lab)
            if f.exists():
                f.replace(f.with_name(f.stem + "_precedente.sql"))
    with E.VERROU:
        p = E.charger_prog()
        ancien = p["epreuves"].get(f"{code}:{n}", {})
        et = {"debut": time.time(), "notes": ancien.get("notes", [])}
        if n == "qcm":
            et["sel"] = tirer(m)
        p["epreuves"][f"{code}:{n}"] = et
        E.sauver_prog(p)
    return {}


def epreuve_qcm(code, n, bons):
    with E.VERROU:
        p = E.charger_prog()
        et = p["epreuves"].get(f"{code}:{n}", {})
        if not et.get("debut") or et.get("rendu") or len(bons) != len(sujet(code, n, et)[2]):
            raise Erreur("Épreuve non commencée.")
        et["bons"] = [bool(b) for b in bons]
        if n == "qcm":
            E.noter_reponses(p, [(E.qid(q), b) for (q, _), b in zip(sujet(code, n, et)[2], et["bons"])])
        E.sauver_prog(p)
    return {}


def epreuve_rendre(code, n):
    p = E.charger_prog()
    et = p["epreuves"].get(f"{code}:{n}", {})
    if not et.get("debut"):
        raise Erreur("Épreuve non commencée.")
    m = module(code)
    titre, duree, qs, labs, d = sujet(code, n, et)
    if et.get("resultat"):                     # déjà corrigée : la note ne bouge plus
        return et["resultat"]
    bons = et.get("bons") or [False] * len(qs)
    exos, pts_code, max_code, acquis_exo = [], 0.0, 0.0, {}
    for i, lab in enumerate(labs):
        err = ""
        try:
            res, _ = corriger(lab, lire_texte(lab))
        except L.Verrou:
            raise Erreur("Une autre session bloque les données (verrou). Dans SQL Developer, fais COMMIT ou ROLLBACK, puis recharge cette page.")
        except Erreur as e:
            res, err = [], str(e)
        ratio = sum(1 for r in res if r[3]) / len(res) if res else 0
        reussi = bool(res) and all(r[3] for r in res)
        pts = (d["exercices"][i].get("points") or 0)
        pts_code, max_code = pts_code + ratio * pts, max_code + pts
        if n == "diag":
            acquis_exo[lab.d["domaine"]] = reussi
        exos.append({"id": lab.id, "titre": lab.titre, "points": pts, "obtenu": round(ratio * pts, 1), "erreur": err,
                     "resultats": resultats_json(res), "solution": lab.d["solution"].strip("\n"), "reussi": reussi})
    mn = round((time.time() - et["debut"]) / 60)
    out = {"exercices": exos, "duree_min": mn, "limite": duree}
    if n == "diag":
        out["bilan"] = []
        for cle, dom in d["domaines"].items():
            r = [b for (q, _), b in zip(qs, bons) if q["domaine"] == cle]
            ok = bool(r) and sum(r) / len(r) >= E.SEUIL and acquis_exo.get(cle, True)
            out["bilan"].append({"nom": dom["nom"], "etapes": dom["etapes"], "bons": sum(r), "total": len(r), "acquis": ok,
                                 "exercice": acquis_exo.get(cle)})
    else:
        defaut = 1 if n == "qcm" else 0.5
        pts_qcm = sum(q.get("points", defaut) for (q, _), b in zip(qs, bons) if b)
        max_qcm = sum(q.get("points", defaut) for q, _ in qs)
        out.update({"note": round((pts_qcm + pts_code) / ((max_qcm + max_code) or 1) * 20, 1), "qcm": [pts_qcm, max_qcm],
                    "code": [round(pts_code, 1), max_code]})
        out["ratees"] = [{"q": q["q"], "code": q.get("code", "").strip("\n"), "langage": m.get("langage", ""), "juste": q["choix"][q["bonne"] - 1], "expl": q.get("expl", ""),
                          "chapitre": c["id"] if c else None, "chapitre_titre": c["titre"] if c else ""}
                         for (q, c), b in zip(qs, bons) if not b]
    with E.VERROU:
        p = E.charger_prog()
        et = p["epreuves"][f"{code}:{n}"]
        if not et.get("rendu"):
            if "note" in out:
                et["note"] = out["note"]
                et.setdefault("notes", []).append([E.auj().isoformat(), out["note"]])
        et.update(rendu=True, date=E.auj().isoformat(), resultat=out)
        E.sauver_prog(p)
    return out


# ------------------------------------------------------------------ mémos et entraînement libre
def memos():
    out, p = [], E.charger_prog()
    for m in E.modules():
        for c in m["chapitres"]:
            ct = E.contenu(m["code"], c["id"])
            if ct.get("memo"):
                out.append({"id": c["id"], "module": m["code"], "titre": c["titre"], "pages": c.get("pages", ""),
                            "poids": c.get("poids", "moyen"), "a_retenir": ct.get("a_retenir", ""), "memo": ct["memo"],
                            "pieges": ct.get("pieges", []), "oublies": p["rappels"].get(c["id"], {}).get("oublies", []),
                            "vu": bool(p["chapitres"].get(c["id"], {}).get("lu"))})
    return {"modules": [{"code": m["code"], "nom": m.get("nom", m["code"])} for m in E.modules()], "memos": out}


def libre_choix():
    p = E.charger_prog()
    return [{"code": m["code"], "nom": m.get("nom", m["code"]), "chapitres": [
        {"id": c["id"], "titre": c["titre"], "poids": c.get("poids", "moyen"), "vu": bool(p["chapitres"].get(c["id"], {}).get("lu"))}
        for c in m["chapitres"] if E.contenu(m["code"], c["id"]).get("quiz")]} for m in E.modules()]


def libre(ids, n=12):
    qs = [(c, q, m.get("langage", "")) for m in E.modules() for c in m["chapitres"] if c["id"] in ids
          for q in E.contenu(m["code"], c["id"]).get("quiz", [])]
    random.shuffle(qs)
    return {"questions": [dict(question_json(q, i, True, lg), chapitre=c["id"], chapitre_titre=c["titre"])
                          for i, (c, q, lg) in enumerate(qs[:n])]}


def erreurs(n=12):
    """Les questions ratées, à refaire jusqu'à 2 réussites à des jours différents."""
    p = E.charger_prog()
    dues = E.erreurs_dues(p)
    sel = dues[:n]
    random.shuffle(sel)
    return {"total": len(p["erreurs"]), "dues": len(dues), "questions": [
        dict(question_json(q, i, True, m.get("langage", "")), chapitre=c["id"], chapitre_titre=c["titre"])
        for i, (m, c, q) in enumerate(sel)]}


# ------------------------------------------------------------------ recherche dans tous les cours
def simple(s):
    return L.sans_accents(s).lower()


def recherche(q, n=40):
    mots = [x for x in simple(q).split() if x]
    if not mots or len("".join(mots)) < 2:
        return {"resultats": []}
    out = []
    for m in E.modules():
        for c in m["chapitres"]:
            ct = E.contenu(m["code"], c["id"])
            morceaux = [(None, c["titre"], " ".join(c.get("notions", [])) + " " + ct.get("a_retenir", ""), 6)]
            for i, s in enumerate(FI.sections(ct.get("fiche", "").strip("\n"), m.get("langage", "")) if ct.get("fiche") else []):
                morceaux.append((i, s["titre"] or "Introduction", "  ".join(FI.textes(s["blocs"])), 3))
            morceaux.append((None, "Mémo et pièges", "  ".join(ct.get("memo", []) + ct.get("pieges", [])), 2))
            for cle, num, d in E.labs_chapitre(c):
                morceaux.append((f"lab:{num}", f"Lab {num} : {d['titre']}", " ".join(d.get("notions", [])), 2))
            for sec, titre, texte, poids in morceaux:
                t, x = simple(titre), simple(texte)
                if not all(w in t or w in x for w in mots):
                    continue
                pts = sum(poids * 3 * (w in t) + min(3, len(re.findall(r"\b" + re.escape(w), x))) for w in mots)
                pos = next((x.find(w) for w in mots if w in x), 0) if len(x) == len(texte) else 0
                a = max(0, pos - 50)
                a = texte.find(" ", a, pos) + 1 if a and texte.find(" ", a, pos) >= 0 else a      # pas de mot coupé
                out.append((pts, {"module": m["code"], "module_nom": m.get("nom", ""), "chapitre": c["id"], "titre": c["titre"], "partie": titre,
                                  "lien": f"#/lab/{m['code']}/{sec[4:]}" if isinstance(sec, str) else f"#/chapitre/{c['id']}" + (f"/{sec}" if sec is not None else ""),
                                  "extrait": ("… " if a else "") + re.sub(r"\s+", " ", texte[a:a + 170]).strip()}))
    out.sort(key=lambda o: -o[0])
    return {"resultats": [o[1] for o in out[:n]], "total": len(out)}


# ------------------------------------------------------------------ environnement
def environnement():
    lignes = []

    def ajoute(nom, ok, detail, aide=""):
        lignes.append({"nom": nom, "ok": bool(ok), "detail": detail, "aide": "" if ok else aide})

    ajoute("Python", sys.version_info >= (3, 11), f"version {sys.version.split()[0]}", "Installer Python 3.11 ou plus récent.")
    ajoute("Module oracledb", L.oracledb, f"version {L.oracledb.__version__}" if L.oracledb else "absent",
           "Dans un terminal : python -m pip install oracledb, puis relancer ETUDES.bat.")
    for service, role in (("OracleServiceXE", "la base Oracle"), ("OracleOraDB21Home1TNSListener", "l'écouteur réseau (port 1521)")):
        try:
            r = subprocess.run(["sc", "query", service], capture_output=True, text=True, timeout=8,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            marche, trouve = "RUNNING" in r.stdout, r.returncode == 0
        except Exception:
            marche = trouve = False
        ajoute(f"Service {service}", marche, "démarré" if marche else ("arrêté" if trouve else "introuvable"),
               f"C'est {role}. Ouvrir « Services » (Win+R, services.msc), clic droit sur {service}, Démarrer.")
    pwd = os.environ.get("ORACLE_SYSTEM_PWD")
    ajoute("Mot de passe SYSTEM", pwd, "variable ORACLE_SYSTEM_PWD présente" if pwd else "variable ORACLE_SYSTEM_PWD absente",
           "Dans un terminal : setx ORACLE_SYSTEM_PWD \"ton_mot_de_passe\", puis relancer ETUDES.bat.")
    if pwd and L.oracledb:
        try:
            c = L.oracledb.connect(user="SYSTEM", password=pwd, dsn=L.DSN)
            noms = [r[0] for r in c.cursor().execute("select username from dba_users")]
            nb = sum(1 for x in noms if re.search(r"(LAB\d\d|EXAM\d[A-F]|DIAG[A-F])$", x))
            ajoute("Connexion à XEPDB1", True, f"Oracle {c.version}, {nb} schéma(s) de labs créés")
            c.close()
        except Exception as e:
            ajoute("Connexion à XEPDB1", False, str(e).splitlines()[0],
                   "Vérifier les deux services ci-dessus et le mot de passe. La base met 1 à 2 minutes à démarrer après le PC.")
    return {"lignes": lignes, "ok": all(x["ok"] for x in lignes),
            "connexion": {"hote": "localhost", "port": 1521, "service": "XEPDB1"}}
