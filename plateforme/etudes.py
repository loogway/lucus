"""Moteur commun : modules, progrès, maîtrise et oubli, planning.

PARTAGÉ (dans le dépôt)
  modules/<MODULE>/module.toml              le module (nom, semestre, langage)
  modules/<MODULE>/<prof>/version.toml      une version du cours : celle d'un professeur
  modules/<MODULE>/<prof>/parcours.toml     la carte des chapitres ; contenu/<id>.toml fiche et quiz
                          ressources/       les documents du prof ; extraits/ leur texte
                          labs/ examens/ diagnostic/ base/   facultatif (code corrigé sur Oracle, voir labs.py)
  plateforme/config.toml                    calendrier de l'école et valeurs de départ
PRIVÉ (jamais dans le dépôt) : dossier DONNEES, par défaut %LOCALAPPDATA%\\Etudes
  profil.json     modules et professeurs choisis, dates d'examen, temps d'étude, dossiers de cours du PC
  progres.json    lectures, quiz, labs, examens blancs, notes, minutes ; sauvegardes/ ; reponses/ code des labs
Dans le code, « code » = identifiant d'une version (version.toml, id) et « matiere » = dossier du module.
"""
import datetime as dt, hashlib, json, math, os, re, threading, tomllib
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
MODULES = RACINE / "modules"
DONNEES = Path(os.environ.get("ETUDES_DONNEES") or (
    Path(os.environ["LOCALAPPDATA"]) / "Etudes" if os.environ.get("LOCALAPPDATA") else Path.home() / ".local/share/etudes"))
PROG = DONNEES / "progres.json"
PROFIL = DONNEES / "profil.json"
VERROU = threading.RLock()         # à prendre autour de chaque « charger, modifier, sauver » du progrès

SEUIL = 0.8                      # quiz réussi
AUTO = {1: 0.25, 2: 0.5, 3: 0.7, 4: 0.85}   # auto-évaluation -> maîtrise
INTERVALLES = (1, 3, 7)            # un lab réussi est refait de mémoire à J+1, J+3 et J+7
EFFORT = {"fort": 1.3, "normal": 1.0, "faible": 0.8}
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS = ["", "janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def auj():
    return dt.date.today()


def fdate(d, annee=False):
    s = f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month]}"
    return f"{s} {d.year}" if annee else s


# ------------------------------------------------------------------ chargement
def profil():
    """Choix de l'étudiant : {"modules": {matiere: {"prof", "examen_date", ...}}, "dossiers", "reglages", "ignores"}"""
    with VERROU:
        x = {}
        for f in (PROFIL, PROFIL.with_suffix(".avant.json")):
            try:
                x = json.loads(f.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError):
                continue
    for k, v in (("modules", {}), ("dossiers", {}), ("reglages", {}), ("ignores", [])):
        x.setdefault(k, v)
    return x


def sauver_profil(x):
    with VERROU:
        DONNEES.mkdir(parents=True, exist_ok=True)
        if PROFIL.exists():
            PROFIL.with_suffix(".avant.json").write_bytes(PROFIL.read_bytes())
        tmp = PROFIL.with_suffix(".tmp")
        tmp.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(PROFIL)


def config():
    return {**lire_toml(ICI / "config.toml"), **profil()["reglages"]}


CLES_PROG = ("chapitres", "jours", "labs", "epreuves", "erreurs", "rappels", "notes", "lecture", "plan")
SAUV = DONNEES / "sauvegardes"             # une copie de progres.json par jour d'utilisation, 14 gardées


def charger_prog():
    with VERROU:
        p = {}
        if PROG.exists():
            try:
                p = json.loads(PROG.read_text(encoding="utf-8"))
            except ValueError:                           # fichier abîmé (coupure de courant...) : dernière copie saine
                PROG.replace(PROG.with_suffix(".abime.json"))
                for f in sorted(SAUV.glob("progres_*.json"), reverse=True):
                    try:
                        p = json.loads(f.read_text(encoding="utf-8"))
                        break
                    except ValueError:
                        continue
    for k in CLES_PROG:
        p.setdefault(k, {})
    return p


def sauver_prog(p):
    with VERROU:
        copie = SAUV / f"progres_{auj().isoformat()}.json"
        if PROG.exists() and not copie.exists():
            SAUV.mkdir(parents=True, exist_ok=True)
            copie.write_bytes(PROG.read_bytes())
            for vieux in sorted(SAUV.glob("progres_*.json"))[:-14]:
                vieux.unlink()
        DONNEES.mkdir(parents=True, exist_ok=True)
        tmp = PROG.with_suffix(".tmp")
        tmp.write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(PROG)


_CACHE = {}


def lire_toml(f):
    """Contenu d'un fichier TOML ({} s'il n'existe pas), relu seulement quand il a changé."""
    try:
        st = f.stat()
    except OSError:
        return {}
    cle = (st.st_mtime_ns, st.st_size)
    if _CACHE.get(f, (None,))[0] != cle:
        _CACHE[f] = (cle, tomllib.loads(f.read_text(encoding="utf-8")))
    return _CACHE[f][1]


def toutes():
    """Toutes les versions du dépôt : une par module et par professeur."""
    out = []
    for d in sorted(MODULES.iterdir()):
        if not d.is_dir() or not (d / "module.toml").exists():
            continue
        for v in sorted(d.iterdir()):
            if v.is_dir() and (v / "version.toml").exists():
                m = {**lire_toml(d / "module.toml"), **lire_toml(v / "version.toml")}
                m.update(code=m["id"], matiere=d.name, prof=v.name, dossier=v)
                m["chapitres"] = [dict(c, module=m["code"]) for c in lire_toml(v / "parcours.toml").get("chapitre", [])]
                out.append(m)
    return out


PERSO = ("examen_date", "strategie", "examen_mode", "examen_format", "priorite", "effort")      # propres à l'étudiant


def modules():
    """Versions choisies par l'étudiant, avec ses dates et ses priorités, dans l'ordre des périodes."""
    choix, out = profil()["modules"], []
    for m in toutes():
        c = choix.get(m["matiere"])
        if c and c.get("prof") == m["prof"]:
            m.update({k: c[k] for k in PERSO if k in c})
            if m.get("examen_date"):
                try:
                    m["examen_date"] = dt.date.fromisoformat(str(m["examen_date"]))
                except ValueError:
                    m["examen_date"] = None
            out.append(m)
    return sorted(out, key=lambda m: (str(m.get("periode", "")), m["code"]))


def version(code):
    return next((m for m in toutes() if m["code"] == code), None)


_DOSSIERS = {}


def dossier(code):
    if not (_DOSSIERS.get(code) and _DOSSIERS[code].exists()):
        _DOSSIERS.clear()
        _DOSSIERS.update({m["code"]: m["dossier"] for m in toutes()})
    return _DOSSIERS.get(code, MODULES / "_inconnu")


def a_venir():
    return [{"nom": m["nom"], "semestre": m.get("semestre", "?")} for m in lire_toml(MODULES / "a_venir.toml").get("module", [])]


def contenu(code, cid):
    return lire_toml(dossier(code) / "contenu" / f"{cid}.toml")


# ------------------------------------------------------------------ le même chapitre chez un autre professeur
def equivalents(cid):
    """[(version, chapitre)] déclarés équivalents (parcours.toml : equivalents = ["..."]), dans un sens ou dans l'autre."""
    ch = {c["id"]: (m, c) for m in toutes() for c in m["chapitres"]}
    if cid not in ch:
        return []
    ids = list(ch[cid][1].get("equivalents", [])) + [i for i, (_, c) in ch.items() if cid in c.get("equivalents", [])]
    return [ch[i] for i in dict.fromkeys(ids) if i in ch and i != cid]


def appris_ailleurs(p, cid):
    """Version où l'étudiant a déjà réussi un chapitre équivalent (sinon None). Le quiz reste à passer ici."""
    if p["chapitres"].get(cid, {}).get("quiz"):
        return None
    for m, c in equivalents(cid):
        e = p["chapitres"].get(c["id"])
        if e and e.get("quiz") and maitrise(e) >= SEUIL:
            return m
    return None


def labs_chapitre(c):
    """[(clé du progrès, numéro, fiche du lab)] des labs d'un chapitre."""
    out = []
    for n in c.get("labs", []):
        d = lire_toml(dossier(c["module"]) / "labs" / f"{n:02d}" / "lab.toml")
        if d:
            out.append((f"{c['module']}:{n}", n, d))
    return out


def chapitre_du_lab(code, n):
    for m in toutes():
        if m["code"] == code:
            for c in m["chapitres"]:
                if n in c.get("labs", []):
                    return m, c
    return None, None


def lab_reussi(p, cle):
    return bool(p["labs"].get(cle, {}).get("reussi_le"))


def chapitre(cid):
    for m in modules() + toutes():                       # d'abord les versions suivies, avec leurs réglages
        for c in m["chapitres"]:
            if c["id"] == cid:
                return m, c
    return None, None


# ------------------------------------------------------------------ dates d'examen
def periode_num(m):
    x = re.search(r"P(\d)", str(m.get("periode", "")))
    return int(x[1]) if x else None


def session_du_module(m, cfg):
    if m.get("strategie") == "rattrapage":
        return "rattrapage"
    n = periode_num(m)
    if n is None:
        return "juin" if "S6" in str(m.get("semestre", "")) else "fevrier"
    return "fevrier" if n <= 3 else "juin"


def date_examen(m, cfg):
    """(date, confirmée?) : la date du module si connue, sinon le 1er jour de sa session (hypothèse prudente)."""
    v = m.get("examen_date")
    if isinstance(v, dt.date) and m.get("strategie") != "rattrapage":
        return v, True
    s = session_du_module(m, cfg)
    debut = {"fevrier": cfg["session_fevrier"][0], "juin": cfg["session_juin"][0], "rattrapage": cfg["rattrapage"][0]}[s]
    return debut, False


def limite_nouveautes(date_ex, cfg):
    """Dernier jour pour apprendre du nouveau avant un examen (ensuite : révision seulement)."""
    return date_ex - dt.timedelta(days=cfg["revision_finale_jours"])


# ------------------------------------------------------------------ maîtrise et fragilité
def maitrise(e):
    """Niveau de 0 à 1 d'après le dernier quiz (sinon l'auto-évaluation)."""
    if not e:
        return 0.0
    if e.get("quiz"):
        return e["quiz"][-1][1]
    return AUTO.get(e.get("auto"), 0.0)


def retention(e, jour=None):
    """Probabilité de s'en souvenir aujourd'hui (courbe de l'oubli)."""
    if not e or not e.get("derniere"):
        return 0.0
    jours = ((jour or auj()) - dt.date.fromisoformat(e["derniere"])).days
    return math.exp(-max(0, jours) / max(0.5, e.get("S", 1)))


def solidite(e, jour=None):
    return maitrise(e) * retention(e, jour)


def etat_chapitre(e, a_quiz, jour=None):
    """a_lire | a_tester | fragile | a_revoir | solide"""
    jour = jour or auj()
    if not e or not e.get("lu"):
        return "a_lire"
    m = maitrise(e)
    if a_quiz and not e.get("quiz"):
        return "a_tester"
    if m < (SEUIL if a_quiz else 0.7):
        return "fragile"
    if jour >= dt.date.fromisoformat(e["prochaine"]):
        return "a_revoir"
    return "solide"


def acquis(e, a_quiz):
    """Chapitre appris une première fois (compte comme fait pour le planning des nouveautés)."""
    if not e or not e.get("lu"):
        return False
    return maitrise(e) >= (SEUIL if a_quiz else 0.7) or (a_quiz and bool(e.get("quiz")))


def fini(p, c, a_quiz):
    """Chapitre appris ET labs obligatoires réussis."""
    return acquis(p["chapitres"].get(c["id"]), a_quiz) and all(
        lab_reussi(p, cle) or d.get("optionnel") for cle, _, d in labs_chapitre(c))


def ajouter_minutes(p, minutes):
    j = auj().isoformat()
    if minutes > 0:
        p["jours"][j] = round(p["jours"].get(j, 0) + minutes, 2)


def enregistrer(p, cid, score, jour=None):
    """Met à jour la stabilité S (jours) après une lecture évaluée ou un quiz."""
    jour = jour or auj()
    e = p["chapitres"].setdefault(cid, {})
    if score >= SEUIL:
        e["S"] = 2 if not e.get("S") or e.get("rate") else min(60, e["S"] * 2.5)
        e["rate"] = False
    else:
        e["S"], e["rate"] = 1, True
    e["derniere"] = jour.isoformat()
    e["prochaine"] = (jour + dt.timedelta(days=max(1, round(e["S"])))).isoformat()
    return e


def marquer_lu(p, cid, auto):
    e = p["chapitres"].setdefault(cid, {})
    e.setdefault("lu", auj().isoformat())
    e["auto"] = int(auto)
    return enregistrer(p, cid, AUTO.get(int(auto), 0))


def noter_quiz(p, cid, bons, total):
    e = p["chapitres"].setdefault(cid, {})
    e.setdefault("lu", auj().isoformat())
    score = round(bons / total, 2) if total else 0
    e.setdefault("quiz", []).append([auj().isoformat(), score])
    return enregistrer(p, cid, score)


# ------------------------------------------------------------------ labs à refaire de mémoire
def labs_dus(p, jour=None):
    """Labs réussis à refaire de mémoire (J+1, J+3, J+7), chapitres à poids fort d'abord.
    Un lab réussi après avoir vu la solution est dû tout de suite."""
    jour, out = jour or auj(), []
    for m in modules():
        for c in m["chapitres"]:
            for cle, n, d in labs_chapitre(c):
                e = p["labs"].get(cle, {})
                if not e.get("reussi_le"):
                    continue
                fait = len(e.get("revisions", []))
                vue = bool(e.get("solution_vue")) and fait == 0
                echeance = dt.date.fromisoformat(e["reussi_le"]) + dt.timedelta(days=INTERVALLES[min(fait, 2)])
                if vue or (fait < len(INTERVALLES) and echeance <= jour):
                    out.append({"cle": cle, "module": m["code"], "lab": n, "titre": d["titre"], "passage": fait + 1,
                                "chapitre": c["id"], "poids": c.get("poids", "moyen"), "solution_vue": bool(e.get("solution_vue")),
                                "min": max(10, round(d["duree_min"] / 2))})
    return sorted(out, key=lambda x: ({"fort": 0, "moyen": 1}.get(x["poids"], 2), not x["solution_vue"]))


# ------------------------------------------------------------------ carnet d'erreurs
def qid(q):
    """Identifiant stable d'une question (il survit à l'ajout d'autres questions)."""
    return hashlib.md5((q["q"] + q.get("code", "")).encode("utf-8")).hexdigest()[:10]


def noter_reponses(p, reponses):
    """reponses = [[id, juste]]. Une question ratée entre au carnet ; elle en sort après 2 bonnes réponses, à 2 jours différents."""
    j = auj().isoformat()
    for i, juste in reponses:
        e = p["erreurs"].get(str(i))
        if not juste:
            p["erreurs"][str(i)] = {"n": (e or {}).get("n", 0) + 1, "suite": 0, "le": j}
        elif e and (e["suite"] == 0 or e["le"] != j):
            e["suite"], e["le"] = e["suite"] + 1, j
            if e["suite"] >= 2:
                del p["erreurs"][str(i)]


def erreurs_dues(p):
    """[(module, chapitre, question)] à refaire aujourd'hui, les plus souvent ratées d'abord."""
    out, j = [], auj().isoformat()
    if p["erreurs"]:
        for m in modules():
            for c in m["chapitres"]:
                for q in contenu(m["code"], c["id"]).get("quiz", []):
                    e = p["erreurs"].get(qid(q))
                    if e and (e["suite"] == 0 or e["le"] != j):
                        out.append((e["n"], m, c, q))
    return [x[1:] for x in sorted(out, key=lambda x: -x[0])]


# ------------------------------------------------------------------ séance du jour
def tache_faite(p, t):
    """Une tâche de la séance est-elle faite ? (cochée à la main, ou constaté dans le progrès)"""
    if t["id"] in p["plan"].get("coches", []):
        return True
    if t["genre"] == "chapitre":
        return acquis(p["chapitres"].get(t["id"]), bool(contenu(t["module"], t["id"]).get("quiz")))
    if t["genre"] == "lab":
        return lab_reussi(p, t["id"][4:])
    if t["genre"] == "examen":
        e = p["epreuves"].get("/".join(t["lien"].split("/")[2:]).replace("/", ":"), {})
        return bool(e.get("rendu")) and e.get("date", "") >= p["plan"].get("date", "")
    if t["genre"] == "relire":
        return p["chapitres"].get(t["id"], {}).get("derniere", "") >= p["plan"].get("date", "")
    if t["genre"] == "quiz_melange":
        return all(p["chapitres"].get(c, {}).get("derniere", "") >= p["plan"].get("date", "") for c in t["chapitres"])
    if t["genre"] == "lab_memoire":
        return p["plan"].get("date", "") in p["labs"].get(t["id"][5:], {}).get("revisions", [])
    return False


def minutes_faites_plan(p):
    """Minutes de nouveautés déjà faites dans la séance du jour : le planning ne les redonne pas."""
    if p["plan"].get("date") != auj().isoformat():
        return 0
    return sum(t["min"] for t in p["plan"].get("items", []) if t["genre"] in ("chapitre", "lab", "reserve") and tache_faite(p, t))


# ------------------------------------------------------------------ planning
def capacite(d, cfg):
    if d in cfg["feries"]:
        return cfg["min_ferie"]
    return {5: cfg["min_samedi"], 6: cfg["min_dimanche"]}.get(d.weekday(), cfg["min_semaine"])


def taches_module(m, p, cfg):
    """Tâches de NOUVEAUTÉS restantes d'un module, dans l'ordre du cours."""
    out = []
    for c in m["chapitres"]:
        a_quiz = bool(contenu(m["code"], c["id"]).get("quiz"))
        if not acquis(p["chapitres"].get(c["id"]), a_quiz):
            lec = p["lecture"].get(c["id"], {})           # déjà lu en partie : il reste moins à faire
            lu = len(lec.get("lues", [])) / lec["total"] if lec.get("total") else 0
            out.append({"id": c["id"], "module": m["code"], "nom": c["titre"],
                        "min": max(10, round(c["minutes"] * cfg["marge"] * (1 - 0.6 * min(1, lu)) * (0.5 if appris_ailleurs(p, c["id"]) else 1))), "dispo": auj(), "genre": "chapitre",
                        "lien": f"#/chapitre/{c['id']}"})
        for cle, n, d in labs_chapitre(c):
            if not lab_reussi(p, cle):
                out.append({"id": f"lab:{cle}", "module": m["code"], "nom": f"Lab {n} : {d['titre']}",
                            "min": round(d["duree_min"] * cfg["marge"]), "dispo": auj(), "genre": "lab",
                            "lien": f"#/lab/{m['code']}/{n}"})
    if m.get("etat") == "en_cours":                      # cours pas encore publié
        fin = cfg["periodes"].get(f"P{periode_num(m)}")
        if fin and fin > auj():
            semaine = auj()
            while semaine < fin:
                semaine = min(fin, semaine + dt.timedelta(days=7))
                out.append({"id": f"{m['code']}:a_venir:{semaine}", "module": m["code"],
                            "nom": "Nouveau cours publié cette semaine (estimation)",
                            "min": cfg["cours_a_venir_min_par_semaine"], "dispo": semaine, "genre": "reserve"})
    return out


def taches_reserves(cfg):
    out = []
    for r in cfg.get("reserve", []):
        if r["fin"] < auj() and r["debut"] < auj() - dt.timedelta(days=60):
            continue
        debut = max(r["debut"], auj())
        semaines = max(1, math.ceil((r["fin"] - r["debut"]).days / 7))
        d = r["debut"]
        for i in range(semaines):
            d = min(r["fin"], r["debut"] + dt.timedelta(days=7 * (i + 1)))
            out.append({"id": f"reserve:{r['nom']}:{i}", "module": "_RESERVE", "nom": r["nom"],
                        "min": round(r["minutes"] / semaines), "dispo": max(d, debut), "genre": "reserve",
                        "session": r["session"]})
    return out


def epreuves_prevues(m, p):
    """Examens blancs que le module propose encore : d'abord les écrits, sinon le mélangé tiré des quiz."""
    out = []
    for f in sorted((m["dossier"] / "examens").glob("exam*.toml")):
        n = f.stem[4:]
        if not p["epreuves"].get(f"{m['code']}:{n}", {}).get("rendu"):
            out.append({"nom": f"Examen blanc {n}", "min": lire_toml(f)["duree_min"], "lien": f"#/examen/{m['code']}/{n}"})
    if not out and any(contenu(m["code"], c["id"]).get("quiz") for c in m["chapitres"]):
        out.append({"nom": "Examen blanc mélangé", "min": 45, "lien": f"#/examen/{m['code']}/qcm"})
    return [dict(x, id=f"examen:{m['code']}:{i}", module=m["code"], genre="examen", partiel=False) for i, x in enumerate(out)]


def phase_finale(jours, mods, p, cfg, limites, examens):
    """Entre la fin des nouveautés et l'examen : examens blancs (un de chaque module d'abord), puis relecture des mémos."""
    par_date = {j["date"]: j for j in jours}
    files = {m["code"]: epreuves_prevues(m, p) for m in mods}
    veilles = {examens[m["code"]][0] - dt.timedelta(days=1) for m in mods}
    d, fin = auj(), max(veilles, default=auj())
    while d <= fin:
        if d not in par_date:
            par_date[d] = {"date": d, "cap": capacite(d, cfg), "items": []}
        actifs = [c for c in files if limites[c] < d < examens[c][0]]
        reste = par_date[d]["cap"] / (2 if d in veilles else 1) - sum(i["min"] for i in par_date[d]["items"])
        while True:
            x = next((files[c][0] for c in sorted(actifs, key=lambda c: int(files[c][0]["id"].split(":")[2]) if files[c] else 99)
                      if files[c] and files[c][0]["min"] <= reste), None)
            if not x:
                break
            files[x["module"]].pop(0)
            par_date[d]["items"].append(x)
            reste -= x["min"]
        if d in veilles:
            par_date[d]["items"].append({"id": "memos", "module": "_MEMOS", "nom": "Relire les mémos, puis dormir tôt", "min": 30,
                                         "genre": "memos", "lien": "#/memos", "partiel": False})
        d += dt.timedelta(days=1)
    return [par_date[d] for d in sorted(par_date)]


def planifier(cfg=None, p=None, horizon=None):
    """Simulation jour par jour : chaque jour, la capacité (moins la part révision) va au module
    le plus « sous pression » = minutes restantes x effort / jours de travail avant sa limite."""
    cfg, p = cfg or config(), p or charger_prog()
    mods = modules()
    limites, examens = {}, {}
    files = {}
    for m in mods:
        d, ok = date_examen(m, cfg)
        examens[m["code"]] = (d, ok)
        limites[m["code"]] = limite_nouveautes(d, cfg)
        files[m["code"]] = [dict(t) for t in taches_module(m, p, cfg)]
    files["_RESERVE"] = [dict(t) for t in taches_reserves(cfg)]
    if files["_RESERVE"]:
        limites["_RESERVE"] = limite_nouveautes(cfg["session_fevrier"][0], cfg)
    effort = {m["code"]: EFFORT.get(m.get("effort", "normal"), 1.0) for m in mods}
    effort["_RESERVE"] = 1.0
    # Module dont les cours ont lieu en ce moment : priorité, pour suivre la classe au lieu de l'empiler.
    bonus = {m["code"]: 1.6 for m in mods if m.get("etat") == "en_cours"}

    # Modules « priorite = true » (module.toml) : ils prennent une part fixe de chaque journée jusqu'à ce qu'ils soient finis.
    prioritaires = {m["code"] for m in mods if m.get("priorite")}
    part_prio = cfg.get("part_priorite", 0.5)

    fin_sim = horizon or max([cfg["rattrapage"][0]] + list(limites.values()))
    jours, fins = [], {}
    d = auj()
    while d <= fin_sim and any(files.values()):
        cap = capacite(d, cfg)
        libre = round(cap * (1 - cfg["part_revision"]))
        if d == auj():
            libre = max(0, libre - minutes_faites_plan(p))
        items = []

        def pression(code):
            if not any(t["dispo"] <= d for t in files[code]):
                return -1
            reste = sum(t["min"] for t in files[code])
            jours_restants = max(1, sum(1 for k in range((limites[code] - d).days + 1)
                                        if capacite(d + dt.timedelta(days=k), cfg) > 0))
            retard = 1000 if d > limites[code] else 0
            return retard + reste * effort[code] * bonus.get(code, 1) / jours_restants

        # Le temps du jour est partagé entre les 2 modules les plus sous pression (au prorata),
        # pour avancer plusieurs modules de front et ne pas en laisser un dormir des semaines.
        # S'il reste un module prioritaire, il a sa part garantie et les autres se partagent le reste.
        actifs = sorted((c for c in files if pression(c) >= 0), key=pression, reverse=True)
        prio = next((c for c in actifs if c in prioritaires), None)
        autres = [c for c in actifs if c not in prioritaires] if prio else actifs
        parts, reste_jour = {}, libre
        if prio:
            parts[prio] = libre * part_prio if autres else libre
            reste_jour = libre - parts[prio]
        choisis = autres[:2]
        total_p = sum(pression(c) for c in choisis) or 1
        partage = {c: reste_jour * pression(c) / total_p for c in choisis}
        if len(choisis) == 2 and min(partage.values()) < 20:        # pas de miette de moins de 20 min
            partage = {choisis[0]: reste_jour}
        parts.update(partage)
        for code in list(parts):
            budget = round(parts[code])
            while budget >= 10:
                t = next((t for t in files[code] if t["dispo"] <= d), None)
                if not t:
                    break
                m_ = min(t["min"], budget)
                if m_ < t["min"] and m_ < 15:
                    break
                items.append({"id": t["id"], "module": code, "nom": t["nom"], "min": m_, "genre": t["genre"],
                              "lien": t.get("lien", "#/planning"),
                              "partiel": m_ < t["min"] or t.get("entame", False)})
                t["min"] -= m_
                t["entame"] = True
                budget -= m_
                if t["min"] <= 0:
                    files[code].remove(t)
                    fins[t["id"]] = d
                    if not files[code]:
                        fins["fin:" + code] = d
        jours.append({"date": d, "cap": cap, "items": items})
        d += dt.timedelta(days=1)

    bilan = {}
    for code in files:
        if code == "_RESERVE" and not limites.get(code):
            continue
        fin = fins.get("fin:" + code)
        reste = sum(t["min"] for t in files[code])
        lim = limites[code]
        if reste > 0 or (fin and fin > lim):
            etat = "danger"
        elif fin and (lim - fin).days < 4:
            etat = "juste"
        else:
            etat = "ok"
        bilan[code] = {"fin": fin, "limite": lim, "etat": etat, "reste_non_place": reste,
                       "examen": examens.get(code, (cfg["session_fevrier"][0], False))}
    return {"jours": phase_finale(jours, mods, p, cfg, limites, examens), "bilan": bilan, "fins": fins}


def manque_par_jour(plan, cfg):
    """Minutes supplémentaires par jour qu'il faudrait pour tout faire tenir (approximation)."""
    pires = [b for b in plan["bilan"].values() if b["etat"] == "danger"]
    if not pires:
        return 0
    dernier = max(b["limite"] for b in pires)
    jours = max(1, (dernier - auj()).days)
    surplus = 0
    for code, b in plan["bilan"].items():
        if b["etat"] == "danger" and b["fin"] and b["fin"] > b["limite"]:
            surplus += sum(i["min"] for j in plan["jours"] if b["limite"] < j["date"] <= b["fin"]
                           for i in j["items"] if i["module"] == code and i["genre"] != "examen")
        surplus += b["reste_non_place"]
    return math.ceil(surplus / jours / (1 - cfg["part_revision"]))


# ------------------------------------------------------------------ révisions du jour
def revisions(p, mods=None, jour=None):
    """Chapitres à revoir aujourd'hui : fragiles d'abord, puis échéance passée, du plus oublié au moins oublié."""
    jour = jour or auj()
    out = []
    for m in mods or modules():
        for c in m["chapitres"]:
            e = p["chapitres"].get(c["id"])
            a_quiz = bool(contenu(m["code"], c["id"]).get("quiz"))
            et = etat_chapitre(e, a_quiz, jour)
            if et in ("fragile", "a_revoir", "a_tester"):
                out.append({"id": c["id"], "module": m["code"], "titre": c["titre"], "etat": et,
                            "solidite": round(solidite(e, jour), 2), "poids": c.get("poids", "moyen"),
                            "min": 15 if et == "fragile" else 10})
    rang = {"fragile": 0, "a_tester": 1, "a_revoir": 2}
    poids = {"fort": 0, "moyen": 1, "faible": 2}
    return sorted(out, key=lambda r: (rang[r["etat"]], r["solidite"], poids.get(r["poids"], 1)))
