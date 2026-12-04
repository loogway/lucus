"""Extrait le texte des documents de chaque version de module.

Usage : python extraire.py            (incrémental : ne refait que les fichiers nouveaux ou modifiés)
        python extraire.py --tout     (refait tout)

Lit modules/<MODULE>/<prof>/ressources, tp_devoirs et anciens_examens.
Écrit extraits/<nom>.txt et extraits/index.json, qui servent à rédiger les fiches et à ouvrir les PDF dans l'application.
Vidéos, exécutables, archives .rar : ignorés. Les PDF demandent pypdfium2 (ou pypdf) ; les .doc demandent Word.
"""
import hashlib, io, json, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
from xml.etree import ElementTree

RACINE = Path(__file__).resolve().parent.parent
MODULES = RACINE / "modules"
DOSSIERS = ["ressources", "tp_devoirs", "anciens_examens"]
IGNORES = {".mp4", ".exe", ".rar", ".ini", ".iso", ".vmdk"}
# Fichiers partagés dans Teams qui ne sont pas du cours (logiciels, clés, calendrier en double).
HORS_COURS = re.compile(r"vmware|licen[cs]e|keys|calendrier", re.I)
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".bmp"}
TEXTE = {".sql", ".txt", ".md", ".csv", ".py", ".java", ".sh", ".conf", ".html", ".xml"}


def texte_pdf(donnees):
    """pypdfium2 garde les espaces entre les mots (pypdf les perd sur les diaporamas LaTeX)."""
    try:
        import pypdfium2
        doc = pypdfium2.PdfDocument(donnees)
        brut = []
        try:
            for i in range(len(doc)):
                page = doc[i]
                try:
                    tp = page.get_textpage()
                    brut.append(tp.get_text_range().replace("\r\n", "\n"))
                    tp.close()
                except Exception as e:
                    brut.append(f"[page illisible : {e}]")
                finally:
                    page.close()
        finally:
            doc.close()
    except ImportError:
        import pypdf
        brut = [(p.extract_text() or "") for p in pypdf.PdfReader(io.BytesIO(donnees)).pages]
    pages = []
    for i, t in enumerate(brut, 1):
        # Diaporama : une diapo dévoilée en plusieurs étapes = pages dont le texte est inclus dans la suivante.
        suivant = brut[i] if i < len(brut) else ""
        if t.strip() and suivant.startswith(t.strip()[:-12] if len(t.strip()) > 40 else "\0"):
            continue
        pages.append(f"\n===== page {i} =====\n{t}")
    return "".join(pages), len(brut)


def texte_docx(donnees):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    xml = zipfile.ZipFile(io.BytesIO(donnees)).read("word/document.xml")
    lignes = []
    for para in ElementTree.fromstring(xml).iter(ns + "p"):
        lignes.append("".join(t.text or "" for t in para.iter(ns + "t")))
    return "\n".join(lignes), None


def texte_doc(chemin):
    """Ancien format Word : conversion en .docx par Word (COM), puis lecture."""
    with tempfile.TemporaryDirectory() as tmp:
        sortie = Path(tmp) / "conv.docx"
        script = (
            "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
            f"$d = $w.Documents.Open('{str(chemin).replace(chr(39), chr(39) * 2)}', $false, $true); "
            f"$d.SaveAs2('{sortie}', 16); $d.Close($false); $w.Quit()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True,
                       capture_output=True, timeout=180)
        return texte_docx(sortie.read_bytes())


def texte_brut(donnees):
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return donnees.decode(enc), None
        except UnicodeDecodeError:
            pass


def extraire_un(nom, donnees, chemin=None):
    ext = Path(nom).suffix.lower()
    if ext == ".pdf":
        return texte_pdf(donnees)
    if ext == ".docx":
        return texte_docx(donnees)
    if ext == ".doc" and chemin:
        return texte_doc(chemin)
    if ext in TEXTE:
        return texte_brut(donnees)
    return None


def nom_sortie(rel):
    return re.sub(r"[^\w.-]+", "_", rel).strip("_")[:150] + ".txt"


def sources(racine):
    for d in DOSSIERS:
        for f in sorted((racine / d).rglob("*")):
            if f.is_file():
                yield f, f.relative_to(racine).as_posix()


def traiter_version(m, tout):
    racine = m["dossier"]
    dest = racine / "extraits"
    dest.mkdir(exist_ok=True)
    if tout:                                   # repartir de zéro : pas de vieux extraits orphelins
        for vieux in dest.glob("*.txt"):
            vieux.unlink()
    fichier_index = dest / "index.json"
    index = {} if tout or not fichier_index.exists() else json.loads(fichier_index.read_text(encoding="utf-8"))
    vus = set()
    for f, rel in sources(racine):
        ext = f.suffix.lower()
        if ext in IGNORES or HORS_COURS.search(f.name):
            continue
        md5 = hashlib.md5(f.read_bytes()).hexdigest()          # la date ne veut rien dire après un clone Git
        if ext == ".zip":
            entrees = [(f"{rel}::{n}", n) for n in zipfile.ZipFile(f).namelist() if not n.endswith("/")]
        else:
            entrees = [(rel, None)]
        for rel_e, membre in entrees:
            vus.add(rel_e)
            ancien = index.get(rel_e)
            if ancien and ancien.get("md5") == md5:
                continue
            info = {"source": rel, "membre": membre, "md5": md5, "taille": f.stat().st_size}
            ext_e = Path(membre or f.name).suffix.lower()
            if ext_e in IMAGES:
                info["genre"] = "image"
            else:
                try:
                    donnees = zipfile.ZipFile(f).read(membre) if membre else f.read_bytes()
                    res = extraire_un(membre or f.name, donnees, None if membre else f)
                    if res is None:
                        info["genre"] = "non_lu"
                    else:
                        txt, pages = res
                        sortie = nom_sortie(rel_e)
                        (dest / sortie).write_text(f"SOURCE : {rel_e}\n\n{txt}", encoding="utf-8")
                        info.update(genre="texte", fichier=sortie, pages=pages, caracteres=len(txt.strip()))
                except Exception as e:
                    info.update(genre="erreur", erreur=str(e)[:300])
            index[rel_e] = info
            print(f"  [{info['genre']:7}] {rel_e}")
    for rel_e in [k for k in index if k not in vus]:  # fichier supprimé côté Teams
        fic = index.pop(rel_e).get("fichier")
        if fic and (dest / fic).exists():
            (dest / fic).unlink()
    fichier_index.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return index


def main():
    import etudes as E
    for m in E.toutes():
        print(f"== {m['matiere']}/{m['prof']}")
        n = {}
        for v in traiter_version(m, "--tout" in sys.argv).values():
            n[v["genre"]] = n.get(v["genre"], 0) + 1
        print(f"   total : {n}")


if __name__ == "__main__":
    main()
