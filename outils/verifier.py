"""Vérifie tout le contenu partagé. À lancer avant d'envoyer ses changements (le hook Git et GitHub le font aussi).

    python outils/verifier.py

Contrôle : fiches et quiz complets, identifiants uniques, liens entre chapitres, mise en page sans mot perdu,
et surtout qu'aucune donnée privée ne part dans le dépôt. Code de sortie 1 s'il y a une erreur.
N'a besoin que de Python 3.11 ou plus récent. Les labs Oracle se vérifient à part : python plateforme/labs.py <ID>
"""
import re, subprocess, sys, tomllib
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "plateforme"))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import etudes as E
import fiche as FI

erreurs, avis = [], []
err = lambda ou, quoi: erreurs.append(f"{ou} : {quoi}")
note = lambda ou, quoi: avis.append(f"{ou} : {quoi}")


def rel(f):
    return Path(f).resolve().relative_to(RACINE).as_posix()


# ------------------------------------------------------------------ données privées et fichiers interdits
PRIVE = [(re.compile(r"[A-Za-z]:\\{1,2}Users\\{1,2}(?!(?:moi|toi|nom|Public|Default|Administrat\w+|%USERNAME%|%username%|<)\b)[\w.-]+", re.I), "chemin d'un dossier personnel"),
         (re.compile(r"/home/(?!reseau|user|toi|moi|ahmed|etudiant)[a-z][\w-]+/(Documents|Bureau|Desktop|Téléchargements)"), "chemin d'un dossier personnel"),
         (re.compile(r"OneDrive - \w+"), "chemin OneDrive"),
         (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY"), "clé ou jeton secret")]
INTERDITS = re.compile(r"(^|/)(progres\w*(\.\w+)*\.json|profil(\.avant)?\.json|reponse\w*\.sql|objets_\w+\.sql|\.env)$|(^|/)(sauvegardes|reponses|archives|A_TRIER)/|licen[cs]e.*key|vmware", re.I)
EXT_INTERDITES = {".exe", ".msi", ".iso", ".rar", ".vmdk", ".mp4", ".mkv", ".avi", ".pem", ".key", ".pfx"}
TEXTE = {".py", ".toml", ".md", ".txt", ".html", ".sql", ".json", ".bat", ".yml", ".java"}


def fichiers():
    r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=RACINE, capture_output=True)
    if r.returncode == 0 and r.stdout:
        return [RACINE / x for x in r.stdout.decode("utf-8").split("\0") if x and (RACINE / x).is_file()]
    return [f for f in RACINE.rglob("*") if f.is_file() and not re.search(r"(^|/)(\.git|archives|A_TRIER|__pycache__)/", rel(f))]


def verifier_fichiers():
    for f in fichiers():
        n = rel(f)
        if INTERDITS.search(n) or f.suffix.lower() in EXT_INTERDITES:
            err(n, "ce genre de fichier ne doit pas être partagé")
        if f.stat().st_size > 50_000_000:
            err(n, "plus de 50 Mo")
        if f.suffix.lower() in TEXTE and f.name != "verifier.py":
            t = f.read_text(encoding="utf-8", errors="replace")
            for motif, quoi in PRIVE:
                if "/extraits/" in n and quoi.startswith("chemin"):      # texte du prof recopié tel quel
                    continue
                if x := motif.search(t):
                    err(n, f"{quoi} (ligne {t[:x.start()].count(chr(10)) + 1})")


# ------------------------------------------------------------------ contenu
def verifier_version(m, ids, prefixes):
    ou = f"{m['matiere']}/{m['prof']}"
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", m["code"]):
        err(ou, f"id « {m['code']} » : majuscules, chiffres et _ seulement")
    for k in ("professeur", "periode", "etat"):
        if not m.get(k):
            err(ou, f"version.toml : « {k} » manque")
    if m.get("etat") not in ("fini", "en_cours", "pas_commence"):
        err(ou, "version.toml : etat doit être fini, en_cours ou pas_commence")
    if m.get("langage", "") not in ("", "sql", "java"):
        err(ou, "langage doit être sql, java ou absent")
    if not m["chapitres"]:
        note(ou, "aucun chapitre dans parcours.toml")
    docs = [f.name.lower() for f in (m["dossier"] / "ressources").rglob("*") if f.is_file()] if (m["dossier"] / "ressources").exists() else []
    labs_vus = Counter()
    for c in m["chapitres"]:
        cid = c.get("id", "?")
        o = f"{ou} {cid}"
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[\w.]+", cid):
            err(o, "id de chapitre : ABREGE-numéro")
        if cid in ids:
            err(o, f"id déjà utilisé par {ids[cid]}")
        ids[cid] = ou
        for k in ("titre", "minutes"):
            if not c.get(k):
                err(o, f"parcours.toml : « {k} » manque")
        if c.get("poids", "moyen") not in ("fort", "moyen", "faible"):
            err(o, "poids : fort, moyen ou faible")
        if c.get("doc") and not any(c["doc"].lower() in d for d in docs):
            note(o, f"le document « {c['doc']} » n'est pas dans ressources/")
        for n in c.get("labs", []):
            labs_vus[n] += 1
            if not (m["dossier"] / "labs" / f"{n:02d}" / "lab.toml").exists():
                err(o, f"lab {n} introuvable")
        f = m["dossier"] / "contenu" / f"{cid}.toml"
        if not f.exists():
            note(o, "pas encore de fiche")
            continue
        verifier_contenu(o, E.lire_toml(f), m.get("langage", ""))
    for n, k in labs_vus.items():
        if k > 1:
            err(ou, f"le lab {n} est dans {k} chapitres")
    connus = {c.get("id") for c in m["chapitres"]}
    for f in (m["dossier"] / "contenu").glob("*.toml"):
        if f.stem not in connus:
            err(rel(f), "fiche sans chapitre dans parcours.toml")
    if (m["dossier"] / "labs").exists():
        p = m.get("schema_prefixe", m["code"].replace("_", "")[:10] + "_")
        if p in prefixes:
            err(ou, f"schema_prefixe « {p} » déjà utilisé par {prefixes[p]} : les labs écraseraient les mêmes schémas Oracle")
        prefixes[p] = ou


def verifier_contenu(o, d, lg):
    for k in ("a_retenir", "fiche", "memo", "quiz"):
        if not d.get(k):
            note(o, f"« {k} » est vide")
    if d.get("fiche"):
        s = FI.analyser(d["fiche"].strip("\n"), lg, FI.minuscule())
        mots = lambda t: Counter(re.findall(r"\w+", t.casefold()))
        a, b = mots(d["fiche"]), mots(" ".join(FI.textes(s)))
        if a != b:
            err(o, f"la mise en page de la fiche perd ou ajoute des mots : {list((a - b) + (b - a))[:6]}")
    if 0 < len(d.get("quiz", [])) < 4:
        note(o, "moins de 4 questions : le quiz ne prouve pas grand-chose")
    vues = set()
    for i, q in enumerate(d.get("quiz", []), 1):
        qo = f"{o} question {i}"
        ch = q.get("choix", [])
        if not q.get("q") or len(ch) < 2:
            err(qo, "il faut « q » et au moins 2 choix")
            continue
        if len(set(ch)) != len(ch):
            err(qo, "deux choix identiques")
        if not isinstance(q.get("bonne"), int) or not 1 <= q["bonne"] <= len(ch):
            err(qo, f"« bonne » doit être un numéro de 1 à {len(ch)}")
        if not q.get("expl"):
            note(qo, "pas d'explication")
        cle = E.qid(q)
        if cle in vues:
            err(qo, "question en double")
        vues.add(cle)


def main():
    verifier_fichiers()
    casse = False
    for f in (RACINE / "modules").rglob("*.toml"):
        try:
            tomllib.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError) as e:
            casse = True
            err(rel(f), f"fichier illisible : {e}")
    toutes = []
    if not casse:
        toutes = E.toutes()
        codes, ids, prefixes = {}, {}, {}
        for m in toutes:
            ou = f"{m['matiere']}/{m['prof']}"
            if m["code"] in codes:
                err(ou, f"id « {m['code']} » déjà utilisé par {codes[m['code']]}")
            codes[m["code"]] = ou
            verifier_version(m, ids, prefixes)
        for m in toutes:
            for c in m["chapitres"]:
                for x in c.get("equivalents", []):
                    if x not in ids:
                        err(f"{m['matiere']}/{m['prof']} {c.get('id')}", f"équivalent inconnu : {x}")
                    elif ids[x] == f"{m['matiere']}/{m['prof']}":
                        err(f"{m['matiere']}/{m['prof']} {c.get('id')}", f"l'équivalent {x} est dans la même version")
        for d in (RACINE / "modules").iterdir():
            if d.is_dir() and not any(m["matiere"] == d.name for m in toutes):
                err(rel(d), "module sans version (il faut <prof>/version.toml)")
    for a in avis:
        print("  à savoir :", a)
    for e in erreurs:
        print("  ERREUR   :", e)
    print(f"{len(toutes)} version(s), {sum(len(m['chapitres']) for m in toutes)} chapitres : {len(erreurs)} erreur(s), {len(avis)} remarque(s).")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
