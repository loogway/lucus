"""Prépare une nouvelle version de module (celle d'un autre professeur, ou un module tout neuf).

    python outils/nouveau.py POO "Prénom NOM"                          autre professeur d'un module qui existe
    python outils/nouveau.py RESEAUX "Prénom NOM" --nom "Réseaux locaux" --semestre S5      nouveau module
    python outils/nouveau.py --equivalences POO_NOM                    propose les chapitres qui correspondent chez l'autre prof

Crée modules/<MODULE>/<prof>/ avec version.toml, parcours.toml, un exemple de fiche et le dossier ressources/.
"""
import argparse, re, sys, unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "plateforme"))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import etudes as E

simple = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def creer(module, prof, nom, semestre):
    d = E.MODULES / module
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", module):
        sys.exit("Le code du module s'écrit en majuscules, sans espace ni accent : POO, RESEAUX, ADMIN_UNIX...")
    if not (d / "module.toml").exists():
        if not nom:
            proches = ", ".join(sorted({m["matiere"] for m in E.toutes()}))
            sys.exit(f"Le module {module} n'existe pas. Modules existants : {proches}.\nPour en créer un nouveau, ajoute --nom \"Nom complet du module\".")
        d.mkdir(exist_ok=True)
        (d / "module.toml").write_text(f'nom = "{nom}"\nsemestre = "{semestre}"\n# langage = "java"        # coloration du code : "sql" ou "java", sinon laisse cette ligne en commentaire\n', encoding="utf-8", newline="\n")
    famille = simple(prof.split()[-1])
    slug = re.sub(r"[^a-z0-9]+", "-", famille.lower()).strip("-")
    ident = f"{module}_{re.sub(r'[^A-Z0-9]', '', famille.upper())}"
    v = d / slug
    if v.exists():
        sys.exit(f"{v.relative_to(RACINE)} existe déjà.")
    (v / "contenu").mkdir(parents=True)
    (v / "ressources").mkdir()
    (v / "ressources" / "LISEZ-MOI.txt").write_text("Mets ici les documents du professeur (PDF, sujets de TP). Pas de travaux d'étudiants.\n", encoding="utf-8", newline="\n")
    (v / "version.toml").write_text(f'''id = "{ident}"            # identifiant unique : ne le change plus après, le progrès des étudiants y est attaché
professeur = "{prof}"
annee = "2026-2027"
groupe = ""                  # groupe ou classe, facultatif
periode = "P1"               # P1 à P6
etat = "en_cours"            # "fini", "en_cours" ou "pas_commence"
remarques = ""               # une phrase : ce que contient cette version
''', encoding="utf-8", newline="\n")
    (v / "parcours.toml").write_text(f'''# Carte des chapitres. Une entrée [[chapitre]] = une séance de 15 à 45 minutes.
# id           toujours {ident}-numéro ; ne le change plus après
# doc          morceau du nom du fichier dans ressources/ ; pages = numéros du lecteur PDF
# poids        fort / moyen / faible (importance probable à l'examen)
# equivalents  le même chapitre chez un autre professeur (aide : python outils/nouveau.py --equivalences {ident})

[[chapitre]]
id = "{ident}-1"
titre = "Titre du premier chapitre"
doc = ""
pages = "1-10"
minutes = 25
poids = "moyen"
notions = ["notion 1", "notion 2"]
equivalents = []
''', encoding="utf-8", newline="\n")
    (v / "contenu" / f"{ident}-1.toml").write_text('''a_retenir = "L'idée du chapitre en deux phrases simples."
fiche = \'\'\'
L'IMAGE : une comparaison avec la vie de tous les jours.

PREMIER TITRE EN CAPITALES (p. 3-4)
   Terme : son explication, en une ligne.
   Autre terme : son explication.

UN TABLEAU (p. 5) : des colonnes alignées avec au moins 2 espaces
              Colonne A           Colonne B
   Ligne 1    valeur              valeur
   Ligne 2    valeur              valeur

LES ÉTAPES (p. 6)
   1. Première étape.
   2. Deuxième étape.

Piège classique : l'erreur que tout le monde fait à l'examen.
\'\'\'
memo = ["Point à retrouver de mémoire.", "Autre point."]
pieges = ["Confondre ceci et cela."]

[[quiz]]
q = "Une question qui demande de comprendre, pas de recopier ?"
choix = ["Mauvaise réponse crédible", "Bonne réponse", "Autre erreur fréquente", "Autre erreur fréquente encore"]
bonne = 2
expl = "Page 3. Pourquoi c'est juste, et pourquoi les autres sont fausses."
''', encoding="utf-8", newline="\n")
    print(f"Créé : {v.relative_to(RACINE).as_posix()}/  (id {ident})")
    print("Ensuite :\n  1. mets les documents du prof dans ressources/\n  2. python plateforme/extraire.py      (leur texte, pour rédiger)\n  3. écris parcours.toml et contenu/    (voir CONTRIBUER.md)\n  4. python outils/verifier.py")


def equivalences(ident):
    toutes = E.toutes()
    m = next((x for x in toutes if x["code"] == ident), None)
    if not m:
        sys.exit("Version inconnue. Versions : " + ", ".join(x["code"] for x in toutes))
    vides = set("les des une un le la et ou de du en par pour dans avec sur aux chapitre introduction partie notion notions exemple".split())

    def mots(c):
        t = simple(c["titre"] + " " + c["titre"] + " " + " ".join(c.get("notions", []))).lower()
        return {w[:6] for w in re.findall(r"[a-z0-9]{3,}", t) if w not in vides}
    autres = [(x, c) for x in toutes if x["matiere"] == m["matiere"] and x["code"] != ident for c in x["chapitres"]]
    if not autres:
        sys.exit("Ce module n'a pas d'autre version.")
    print("Propositions, à vérifier en lisant les deux chapitres avant de les écrire dans parcours.toml :\n")
    for c in m["chapitres"]:
        a = mots(c)
        notes = sorted(((len(a & mots(y)) / (min(len(a), len(mots(y))) or 1), y, x) for x, y in autres), key=lambda n: -n[0])
        print(f'{c["id"]}  {c["titre"][:60]}')
        for s, y, x in notes[:2]:
            if s >= 0.3:
                print(f'     {s:4.0%}  equivalents = ["{y["id"]}"]   {y["titre"][:60]} ({x["professeur"]})')


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("module", nargs="?")
    p.add_argument("professeur", nargs="?")
    p.add_argument("--nom")
    p.add_argument("--semestre", default="S5")
    p.add_argument("--equivalences", metavar="ID")
    a = p.parse_args()
    if a.equivalences:
        equivalences(a.equivalences)
    elif a.module and a.professeur:
        creer(a.module, a.professeur.strip(), a.nom, a.semestre)
    else:
        p.print_help()
