"""Labs de code corrigés automatiquement sur Oracle, pour n'importe quel module.

Un module qui a un dossier labs/ (labs/NN/lab.toml) a des labs ; examens/exam1.toml, 2, 3 = examens blancs écrits ;
diagnostic/diagnostic.toml = test de placement ; base/<nom>.sql = jeu de données commun.
Chaque lab a son schéma Oracle, préfixé par « schema_prefixe » du module.toml.

Contrôle du contenu (rejoue toutes les solutions) :  python labs.py [CODE] [numéro de lab]
"""
import datetime as dt, os, re, sys, time, unicodedata
from decimal import Decimal
from pathlib import Path

import etudes as E

try:
    import oracledb
    ErreurBase = oracledb.DatabaseError
except ImportError:                     # la plateforme marche sans ; seuls les labs demandent Oracle
    oracledb = None

    class ErreurBase(Exception):
        pass

DSN = "localhost:1521/XEPDB1"          # toujours la PDB, jamais la racine XE (ORA-65096)
PRIVILEGES = ("CREATE SESSION, CREATE TABLE, CREATE PROCEDURE, CREATE TRIGGER, "
              "CREATE SEQUENCE, CREATE VIEW, CREATE TYPE")

if not os.environ.get("ORACLE_SYSTEM_PWD"):      # variable posée par setx mais session Windows pas rouverte
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as _k:
            os.environ["ORACLE_SYSTEM_PWD"] = winreg.QueryValueEx(_k, "ORACLE_SYSTEM_PWD")[0]
    except Exception:
        pass


class ErreurLab(Exception):
    pass


class Verrou(Exception):
    pass


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------------- contenu
def prefixe(code):
    m = E.lire_toml(E.dossier(code) / "version.toml")
    return m.get("schema_prefixe", code.replace("_", "")[:10] + "_")


class Lab:
    def __init__(self, code, fichier, schema=None):
        d = E.lire_toml(Path(fichier))
        self.module, self.d, self.fichier, self.dossier = code, d, Path(fichier), Path(fichier).parent
        self.id = d["id"]
        self.schema = prefixe(code) + (schema or f"LAB{int(self.id):02d}")
        self.style = d["style"]                      # "script" (code relancé à chaque fois) ou "objets" (objets stockés)
        self.titre, self.cas = d["titre"], d["cas"]
        self.requiert = d.get("requiert", [])
        # le code de l'étudiant est dans ses données privées, jamais à côté de l'énoncé
        self.perso = E.DONNEES / "reponses" / code / self.dossier.relative_to(E.dossier(code))
        self.reponse = self.perso / d.get("fichier_reponse", "reponse.sql")
        texte = ""
        if d.get("base"):
            texte += (E.dossier(code) / "base" / (d["base"] + ".sql")).read_text(encoding="utf-8") + "\n"
        self.texte_setup = texte + d.get("setup", "")

    def nb_verifs(self):
        return sum(len(c["verifs"]) for c in self.cas)


def lab(code, n):
    f = E.dossier(code) / "labs" / f"{int(n):02d}" / "lab.toml"
    if not f.exists():
        raise ErreurLab("Lab inconnu.")
    return Lab(code, f)


def examen(code, n):
    d = E.dossier(code) / "examens"
    ex = dict(E.lire_toml(d / f"exam{n}.toml"))
    if not ex:
        raise ErreurLab("Examen inconnu.")
    ex["labs"] = [Lab(code, d / str(n) / x["fichier"], f"EXAM{n}{'ABCDEF'[i]}") for i, x in enumerate(ex["exercices"])]
    return ex


def diagnostic(code):
    d = E.dossier(code) / "diagnostic"
    dg = dict(E.lire_toml(d / "diagnostic.toml"))
    if not dg:
        raise ErreurLab("Pas de diagnostic pour ce module.")
    dg["labs"] = [Lab(code, d / x["fichier"], f"DIAG{'ABCDEF'[i]}") for i, x in enumerate(dg["exercices"])]
    return dg


# -------------------------------------------------------------------- Oracle
def mdp(schema):
    return f"Bda_{schema.capitalize()}_2026"


def sys_conn():
    if not oracledb:
        raise ErreurLab("Il manque le module Python oracledb : voir l'onglet Environnement.")
    pwd = os.environ.get("ORACLE_SYSTEM_PWD")
    if not pwd:
        raise ErreurLab("Variable ORACLE_SYSTEM_PWD absente : voir l'onglet Environnement.")
    try:
        return oracledb.connect(user="SYSTEM", password=pwd, dsn=DSN)
    except ErreurBase as e:
        raise ErreurLab(f"Oracle ne répond pas ({str(e).splitlines()[0]}). Voir l'onglet Environnement.")


def lab_conn(schema):
    c = oracledb.connect(user=schema, password=mdp(schema), dsn=DSN)
    c.call_timeout = 30000
    c.cursor().execute("ALTER SESSION SET NLS_DATE_FORMAT='DD/MM/RR' NLS_NUMERIC_CHARACTERS=', '")
    return c


def schema_existe(sc, schema):
    return sc.cursor().execute("select count(*) from dba_users where username=:1", [schema]).fetchone()[0] > 0


def supprimer_schema(sc, schema):
    cur = sc.cursor()
    for sid, serial in cur.execute("select sid, serial# from v$session where username=:1", [schema]).fetchall():
        try:
            cur.execute(f"ALTER SYSTEM KILL SESSION '{sid},{serial}' IMMEDIATE")
        except ErreurBase:
            pass
    for _ in range(5):
        try:
            cur.execute(f"DROP USER {schema} CASCADE")
            return
        except ErreurBase as e:
            if e.args[0].code == 1918:      # n'existe pas
                return
            if e.args[0].code != 1940:      # 1940 = encore connecte
                raise
            time.sleep(1)
    raise ErreurLab(f"Impossible de supprimer {schema} : ferme sa connexion dans SQL Developer puis recommence.")


def creer_schema(sc, schema):
    cur = sc.cursor()
    cur.execute(f'CREATE USER {schema} IDENTIFIED BY "{mdp(schema)}" DEFAULT TABLESPACE USERS')
    cur.execute(f"GRANT {PRIVILEGES} TO {schema}")
    cur.execute(f"ALTER USER {schema} QUOTA UNLIMITED ON USERS")   # sinon ORA-01950 au premier INSERT


def vider_schema(conn):
    cur = conn.cursor()
    for _ in range(3):
        objs = cur.execute(
            "select object_name, object_type from user_objects where object_type in "
            "('TABLE','VIEW','SEQUENCE','PROCEDURE','FUNCTION','PACKAGE','TRIGGER','TYPE') "
            "and object_name not like 'BIN$%' and object_name not like 'ISEQ$$%' "
            "order by decode(object_type,'TRIGGER',1,'VIEW',2,'TABLE',3,4)").fetchall()
        if not objs:
            break
        for nom, typ in objs:
            fin = " CASCADE CONSTRAINTS PURGE" if typ == "TABLE" else " FORCE" if typ == "TYPE" else ""
            try:
                cur.execute(f'DROP {typ} "{nom}"{fin}')
            except ErreurBase as e:
                if e.args[0].code == 54 or "DPY-4024" in str(e):
                    raise Verrou()


# ---------------------------------------------------------- decoupage de script
PLSQL_DEBUT = re.compile(r"^\s*(DECLARE\b|BEGIN\b|<<|CREATE\s+(OR\s+REPLACE\s+)?((NON)?EDITIONABLE\s+)?"
                         r"(PROCEDURE|FUNCTION|PACKAGE|TRIGGER|TYPE)\b)", re.I)
SQLPLUS = re.compile(r"^\s*(SET\s+(SERVEROUTPUT|VERIFY|ECHO|FEEDBACK|DEFINE|LINESIZE|PAGESIZE|TIMING|HEADING|"
                     r"AUTOCOMMIT)\b|PROMPT\b|ACCEPT\b|SPOOL\b|EXIT\b|QUIT\b|SHOW\b|DESC(RIBE)?\b|COLUMN\b|"
                     r"CLEAR\b|PAUSE\b|REM\b|UNDEFINE\b|DEFINE\b|VARIABLE\b|PRINT\b|WHENEVER\b|@)", re.I)
EXEC = re.compile(r"^\s*EXEC(UTE)?\s+(.+?);?\s*$", re.I)


def decouper(texte):
    """Decoupe un script facon SQL*Plus en unites executables. Retourne [(sql, numero_question)]."""
    texte = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), texte, flags=re.S)
    unites, buf, mode, q, q_unite = [], [], None, 0, 0

    def emettre(lignes):
        sql = "\n".join(lignes).strip()
        if sql:
            unites.append((sql, q_unite))

    for brute in texte.splitlines():
        ligne = brute.rstrip()
        s = ligne.strip()
        if mode is None:
            m = re.match(r"--\s*Q\s*(\d+)\b", s, re.I)
            if m:
                q = int(m.group(1))
            if not s or s.startswith("--") or s == "/" or SQLPLUS.match(s):
                continue                               # commandes client SQL*Plus : ignorees
            m = EXEC.match(s)
            if m:
                q_unite = q
                emettre([f"BEGIN {m.group(2).rstrip(';')}; END;"])
                continue
            mode, buf, q_unite = ("plsql" if PLSQL_DEBUT.match(s) else "sql"), [], q
        if s == "/":
            emettre(buf)
            mode, buf = None, []
            continue
        buf.append(ligne)
        if mode == "sql":
            code = re.sub(r"--[^']*$", "", s).rstrip()
            if code.endswith(";"):
                buf[-1] = re.sub(r";\s*(--[^']*)?$", "", buf[-1])
                emettre(buf)
                mode, buf = None, []
    if buf:
        if mode == "sql":
            buf[-1] = re.sub(r";\s*$", "", buf[-1])
        emettre(buf)
    return unites


def substituer(texte, entrees):
    """Remplace les &variables SQL*Plus par les valeurs de test."""
    if not entrees:
        return texte
    table = {k.upper(): str(v) for k, v in entrees.items()}
    return re.sub(r"&&?([A-Za-z_]\w*)\.?", lambda m: table.get(m.group(1).upper(), m.group(0)), texte)


class Resultat:
    def __init__(self):
        self.erreurs, self.sortie, self.requetes, self.nb = [], [], {}, 0

    def vide(self):
        return self.nb == 0


def lire_sortie(cur):
    lignes = []
    tab, nb = cur.arrayvar(str, 200, 32767), cur.var(int)
    while True:
        nb.setvalue(0, 200)
        cur.callproc("dbms_output.get_lines", (tab, nb))
        n = nb.getvalue()
        lignes += [x or "" for x in tab.getvalue()[:n]]
        if n < 200:
            return lignes


def message_ora(e):
    txt = str(e)
    if "DPY-4024" in txt or "DPY-4011" in txt:
        raise Verrou()
    err = e.args[0]
    return getattr(err, "code", 0), (getattr(err, "message", txt) or txt).splitlines()[0]


def executer_script(conn, texte, entrees=None, strict=False):
    res = Resultat()
    unites = decouper(substituer(texte, entrees))
    res.nb = len(unites)
    cur = conn.cursor()
    cur.callproc("dbms_output.enable", [None])
    for sql, q in unites:
        try:
            cur.execute(sql)
            if cur.description:
                res.requetes[q] = cur.fetchmany(5000)
        except ErreurBase as e:
            code, msg = message_ora(e)
            if strict:
                raise RuntimeError(f"{msg}\n   dans : {sql[:200]}")
            res.erreurs.append((code, msg, sql.splitlines()[0][:70]))
    res.sortie = lire_sortie(cur)
    for nom, typ, lig, txt in cur.execute("select name, type, line, text from user_errors "
                                          "where attribute='ERROR' order by name, type, sequence").fetchall():
        msg = f"{typ} {nom}, ligne {lig} : {txt.strip()}"
        if strict:
            raise RuntimeError(msg)
        res.erreurs.append((-1, msg, nom))
    return res


def construire(conn, lab):
    """Etat de depart du lab : schema vide puis tables + donnees du setup."""
    vider_schema(conn)
    executer_script(conn, lab.texte_setup, strict=True)
    conn.commit()


def reinit_donnees(conn, lab):
    """Style 'objets' : remet les donnees de base sans toucher aux objets de l'etudiant."""
    cur = conn.cursor()
    unites = decouper(lab.texte_setup)
    tables = [m.group(1).upper() for sql, _ in unites
              if (m := re.match(r"CREATE\s+TABLE\s+(\w+)", sql, re.I))]
    existantes = {r[0] for r in cur.execute("select table_name from user_tables")}
    manquantes = [t for t in tables if t not in existantes]
    if manquantes:
        raise RuntimeError(f"table(s) de base absente(s) : {', '.join(manquantes)}. "
                           "Clique sur « Repartir de zéro ».")
    try:
        fks = cur.execute("select table_name, constraint_name from user_constraints "
                          "where constraint_type='R'").fetchall()
        for t in tables:
            cur.execute(f"ALTER TABLE {t} DISABLE ALL TRIGGERS")
        for t, c in fks:
            cur.execute(f'ALTER TABLE {t} DISABLE CONSTRAINT "{c}"')
        for t in tables:
            cur.execute(f"DELETE FROM {t}")
        for sql, _ in unites:
            if re.match(r"(INSERT|UPDATE|DELETE|MERGE)\b", sql, re.I):
                cur.execute(sql)
        conn.commit()
        for t, c in fks:
            cur.execute(f'ALTER TABLE {t} ENABLE CONSTRAINT "{c}"')
        for t in tables:
            cur.execute(f"ALTER TABLE {t} ENABLE ALL TRIGGERS")
    except ErreurBase as e:
        code, msg = message_ora(e)
        if code == 54:
            raise Verrou()
        raise RuntimeError(msg)


# ------------------------------------------------------------- comparaisons
def norm(v):
    if v is None or v == "<NULL>":
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float, Decimal)):
        return round(float(v), 4)
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    s = str(v).strip()
    if re.fullmatch(r"-?\d+([.,]\d+)?", s):
        return round(float(s.replace(",", ".")), 4)
    return s


def norm_lignes(rows, ordonne):
    out = [tuple(norm(v) for v in r) for r in rows]
    return out if ordonne else sorted(out, key=repr)


def aff(v):
    if v is None:
        return "NULL"
    if isinstance(v, float):
        return str(int(v)) if v == int(v) else str(v)
    return str(v)


def aff_lignes(rows, maxi=8):
    if not rows:
        return "      (aucune ligne)"
    txt = "\n".join("      " + " | ".join(aff(v) for v in r) for r in rows[:maxi])
    return txt + (f"\n      ... ({len(rows)} lignes au total)" if len(rows) > maxi else "")


def comparer_lignes(obtenu, attendu, ordonne=False):
    o, a = norm_lignes(obtenu, ordonne), norm_lignes(attendu, ordonne)
    if o == a:
        return True, ""
    note = "  (l'ordre des lignes compte)" if ordonne and sorted(o, key=repr) == sorted(a, key=repr) else ""
    return False, f"   attendu :{note}\n{aff_lignes(a)}\n   obtenu :\n{aff_lignes(o)}"


def verifier_sortie(lignes, c):
    texte = sans_accents("\n".join(lignes))
    drap = re.I | re.M
    pos = 0
    for motif in c.get("attendu", []):
        m = re.search(sans_accents(motif), texte[pos:] if c.get("ordre") else texte, drap)
        if not m:
            return False, "   il manque une ligne attendue" + (" (ou l'ordre est faux)" if c.get("ordre") else "")
        if c.get("ordre"):
            pos += m.end()
    for motif in c.get("interdit", []):
        if re.search(sans_accents(motif), texte, drap):
            return False, "   l'affichage contient une ligne qui ne devrait pas y être"
    if "nb_lignes" in c and len([x for x in lignes if x.strip()]) != c["nb_lignes"]:
        return False, f"   nombre de lignes affichées : attendu {c['nb_lignes']}, obtenu {len([x for x in lignes if x.strip()])}"
    return True, ""


def aff_sortie(lignes):
    if not lignes:
        return "   affichage obtenu : (rien - DBMS_OUTPUT.PUT_LINE jamais appelé ?)"
    return "   affichage obtenu :\n" + "\n".join("      | " + x for x in lignes[:12]) + \
           ("\n      | ..." if len(lignes) > 12 else "")


def executer_plsql(cur, code):
    """Execute un bloc ou un ordre de test ; retourne (code_ora, message, sortie)."""
    cur.callproc("dbms_output.enable", [None])
    try:
        for sql, _ in decouper(code):
            cur.execute(sql)
        return 0, "", lire_sortie(cur)
    except ErreurBase as e:
        code_ora, msg = message_ora(e)
        return code_ora, msg, lire_sortie(cur)


def une_verif(conn, lab, c, res, texte_reponse):
    """Retourne (ok, detail). res = resultat de l'execution de reponse.sql (style script)."""
    cur = conn.cursor()
    typ = c["type"]
    try:
        if typ == "object":
            r = cur.execute("select status from user_objects where object_name=:1 and object_type=:2",
                            [c["nom"].upper(), c["objtype"].upper()]).fetchone()
            if not r:
                return False, f"   l'objet {c['objtype']} {c['nom']} n'existe pas dans le schéma {lab.schema}"
            errs = cur.execute("select line, text from user_errors where name=:1 and type=:2 order by sequence",
                               [c["nom"].upper(), c["objtype"].upper()]).fetchall()
            if r[0] != "VALID" or errs:
                return False, "   l'objet existe mais ne compile pas :\n" + \
                    "\n".join(f"      ligne {l} : {t.strip()}" for l, t in errs[:5])
            return True, ""

        if typ == "query":
            if "q" in c:
                if c["q"] not in res.requetes:
                    return False, f"   aucune requête SELECT trouvée sous le repère « -- Q{c['q']} » dans l'éditeur"
                rows = res.requetes[c["q"]]
            else:
                rows = cur.execute(c["sql"]).fetchall()
            return comparer_lignes(rows, c["attendu"], c.get("ordonne", False))

        if typ == "output":
            if "plsql" in c:
                code, msg, lignes = executer_plsql(cur, c["plsql"])
                conn.rollback()
                if code:
                    return False, f"   erreur pendant l'appel de test : {msg}"
            else:
                lignes = res.sortie
                if res.erreurs:
                    return False, "   le script s'arrête sur une erreur : " + res.erreurs[0][1]
            ok, det = verifier_sortie(lignes, c)
            return ok, "" if ok else det + "\n" + aff_sortie(lignes)

        if typ == "call":
            r = cur.var(str)
            if "expr" in c:
                cur.execute(f"DECLARE v VARCHAR2(4000); BEGIN v := TO_CHAR({c['expr']}); :r := v; END;", r=r)
            else:
                cur.execute(c["plsql"], r=r)
            val = r.getvalue()
            conn.rollback()
            if "attendu_regex" in c:
                ok = re.search(c["attendu_regex"], val or "", re.I) is not None
            else:
                ok = norm(val) == norm(c["attendu"])
            quoi = c.get("expr", "appel de test")
            return ok, "" if ok else f"   {quoi}\n   attendu : {aff(norm(c.get('attendu', c.get('attendu_regex'))))}\n   obtenu  : {aff(norm(val))}"

        if typ == "raises":
            if "plsql" in c:
                code, msg, lignes = executer_plsql(cur, c["plsql"])
                conn.rollback()
                codes = [code] if code else []
            else:
                codes, lignes = [e[0] for e in res.erreurs], res.sortie
                msg = res.erreurs[0][1] if res.erreurs else ""
            voulu = c.get("ora", 0)
            if voulu == 0:
                if codes:
                    return False, f"   une erreur non traitée remonte : {msg}\n   (elle devait être interceptée par votre section EXCEPTION)"
                ok, det = verifier_sortie(lignes, {"attendu": c.get("sortie", [])})
                return ok, "" if ok else det + "\n" + aff_sortie(lignes)
            if voulu in codes:
                return True, ""
            return False, f"   erreur attendue : ORA-{voulu:05d}\n   obtenu : " + (msg if codes else "aucune erreur")

        if typ in ("trigger", "dml"):
            code, msg = 0, ""
            for sql in c["dml"]:
                code, msg, _ = executer_plsql(cur, sql)
                if code:
                    break
            voulu = c.get("ora", 0)
            try:
                if voulu and code != voulu:
                    return False, f"   ordre : {c['dml'][-1]}\n   erreur attendue : ORA-{voulu:05d}\n   obtenu : " + (msg or "aucune erreur (l'ordre a été accepté)")
                if not voulu and code:
                    return False, f"   ordre : {sql}\n   cet ordre devait réussir, mais : {msg}"
                if "sql" in c:
                    return comparer_lignes(cur.execute(c["sql"]).fetchall(), c["attendu"], c.get("ordonne", False))
                return True, ""
            finally:
                conn.rollback()

        if typ == "session2":
            c2 = lab_conn(lab.schema)
            try:
                rows = c2.cursor().execute(c["sql"]).fetchall()
            finally:
                c2.close()
            ok, det = comparer_lignes(rows, c["attendu"], c.get("ordonne", False))
            return ok, "" if ok else "   (vu depuis une AUTRE session)\n" + det

        if typ == "source":
            if lab.style == "objets":
                noms = [n.split(":")[-1].upper() for n in lab.requiert]
                src = "\n".join(r[0] for n in noms for r in cur.execute(
                    "select text from user_source where name=:1 order by type, line", [n]))
            else:
                src = texte_reponse
            src = re.sub(r"--.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S))
            for motif in c.get("exige", []):
                if not re.search(motif, src, re.I | re.S):
                    return False, "   la construction demandée par l'énoncé n'est pas utilisée dans votre code"
            for motif in c.get("interdit", []):
                if re.search(motif, src, re.I | re.S):
                    return False, "   votre code utilise une construction interdite par l'énoncé"
            return True, ""
        return False, f"   type de vérification inconnu : {typ}"
    except ErreurBase as e:
        code, msg = message_ora(e)
        try:
            conn.rollback()
        except Exception:
            pass
        return False, f"   erreur Oracle pendant la vérification : {msg}"


def objets_requis(conn, lab):
    """Retourne un message si un objet requis manque ou ne compile pas, sinon ''."""
    cur = conn.cursor()
    for spec in lab.requiert:
        typ, nom = spec.split(":")
        typ = typ.upper().replace("_", " ")
        r = cur.execute("select status from user_objects where object_name=:1 and object_type=:2",
                        [nom.upper(), typ]).fetchone()
        if not r:
            return f"l'objet {typ} {nom.upper()} n'existe pas encore dans le schéma {lab.schema}"
        if r[0] != "VALID":
            errs = cur.execute("select line, text from user_errors where name=:1 and type=:2 order by sequence",
                               [nom.upper(), typ]).fetchall()
            return f"{typ} {nom.upper()} existe mais ne compile pas :\n" + \
                "\n".join(f"      ligne {l} : {t.strip()}" for l, t in errs[:6])
    return ""


def corriger(lab, schema=None, reponse=None):
    """Corrige un lab. Retourne la liste [(cas, titre_verif, ok, detail)]."""
    schema = schema or lab.schema
    resultats = []
    lab.schema, ancien = schema, lab.schema
    conn = lab_conn(schema)
    try:
        if lab.style == "script":
            texte = reponse if reponse is not None else (lab.reponse.read_text(encoding="utf-8-sig")
                                                         if lab.reponse.exists() else "")
        else:
            texte = ""
        for i, cas in enumerate(lab.cas, 1):
            res, bloque = Resultat(), ""
            if lab.style == "script":
                construire(conn, lab)
                if cas.get("avant"):
                    executer_script(conn, cas["avant"], strict=True)
                    conn.commit()
                if not decouper(texte):
                    bloque = "l'éditeur ne contient encore aucune instruction"
                else:
                    res = executer_script(conn, texte, cas.get("entrees"))
            else:
                bloque = objets_requis(conn, lab)
                if not bloque:
                    reinit_donnees(conn, lab)
                    if cas.get("avant"):
                        executer_script(conn, cas["avant"], strict=True)
                        conn.commit()
            for c in cas["verifs"]:
                if bloque:
                    ok, det = False, "   " + bloque
                else:
                    ok, det = une_verif(conn, lab, c, res, texte)
                if not ok and c.get("relire"):
                    det += f"\n   à relire : {c['relire']}"
                resultats.append((i, cas, c, ok, det))
            conn.rollback()
        if lab.style == "objets" and not objets_requis(conn, lab):
            reinit_donnees(conn, lab)
    finally:
        lab.schema = ancien
        try:
            conn.close()
        except Exception:
            pass
    return resultats


def instantane(schema):
    conn = lab_conn(schema)
    try:
        cur = conn.cursor()
        snap = {}
        for (t,) in cur.execute("select table_name from user_tables order by 1").fetchall():
            snap[t] = norm_lignes(cur.execute(f'select * from "{t}"').fetchall(), False)
        return snap
    finally:
        conn.close()


# ------------------------------------------------------------ contrôle du contenu
def selftest_lab(lab, sc):
    """Preuve : depart -> tout echoue ; piege -> echoue ; solution -> tout passe, deux fois, donnees identiques."""
    schema = lab.schema + "T"
    supprimer_schema(sc, schema)
    creer_schema(sc, schema)
    pb = []
    try:
        def prepare(script):
            c = lab_conn(schema)
            lab.schema, anc = schema, lab.schema
            try:
                construire(c, lab)
                if script:
                    executer_script(c, script, strict=True)
                    c.commit()
            finally:
                lab.schema = anc
                c.close()

        sol = lab.d["solution"]
        if lab.style == "script":
            depart = corriger(lab, schema, lab.d.get("gabarit", ""))
            piege = corriger(lab, schema, lab.d["piege"]) if lab.d.get("piege") else None
            r1 = corriger(lab, schema, sol)
            s1 = instantane(schema)
            r2 = corriger(lab, schema, sol)
            s2 = instantane(schema)
        else:
            prepare("")
            depart = corriger(lab, schema)
            piege = None
            if lab.d.get("piege"):
                prepare(lab.d["piege"])
                piege = corriger(lab, schema)
            prepare(sol)
            s0 = instantane(schema)
            r1 = corriger(lab, schema)
            s1 = instantane(schema)
            r2 = corriger(lab, schema)
            s2 = instantane(schema)
            if s0 != s1:
                pb.append("la correction modifie les données de base")
        passent = [r[2].get("titre", r[2]["type"]) for r in depart if r[3]]
        if passent:
            pb.append(f"vérification(s) réussie(s) AVANT tout travail : {passent}")
        if piege is not None and all(r[3] for r in piege):
            pb.append("la réponse piège (codée en dur) passe toutes les vérifications")
        for r in r1:
            if not r[3]:
                pb.append(f"la solution échoue (cas {r[0]}) : {r[2].get('titre', r[2]['type'])}\n{r[4]}")
        if [r[3] for r in r1] != [r[3] for r in r2]:
            pb.append("verdict différent entre deux corrections successives")
        if s1 != s2:
            pb.append("les données diffèrent entre deux corrections successives")
    except Exception as e:
        pb.append(f"exception : {type(e).__name__} : {e}")
    finally:
        supprimer_schema(sc, schema)
    return pb


def selftest_quiz(code, sc):
    """Vérifie la forme de toutes les questions du module et exécute celles qui déclarent une « sortie »."""
    pb, nb, schema = [], 0, prefixe(code) + "LABQZT"
    racine = E.dossier(code)
    sources = [(f.stem, E.lire_toml(f).get("quiz", [])) for f in sorted((racine / "contenu").glob("*.toml"))]
    sources += [(f.stem, E.lire_toml(f)["questions"]) for f in sorted((racine / "examens").glob("exam*.toml"))]
    if (racine / "diagnostic").exists():
        dg = diagnostic(code)
        sources.append(("diagnostic", dg["questions"]))
        pb += [f"diagnostic : domaine inconnu {q['domaine']}" for q in dg["questions"] if q["domaine"] not in dg["domaines"]]
    c = None
    try:
        for nom, qs in sources:
            for i, q in enumerate(qs, 1):
                nb += 1
                if not (1 <= q["bonne"] <= len(q["choix"])):
                    pb.append(f"{nom} q{i} : indice de bonne réponse hors limites")
                if q.get("sortie") is None:
                    continue
                if not c:
                    supprimer_schema(sc, schema)
                    creer_schema(sc, schema)
                    c = lab_conn(schema)
                    for f in sorted((racine / "base").glob("*.sql")):
                        executer_script(c, f.read_text(encoding="utf-8"), strict=True)
                    c.commit()
                err, _, lignes = executer_plsql(c.cursor(), q["code"])
                c.rollback()
                obtenu = lignes + ([f"ORA-{err:05d}"] if err else [])
                if [x.strip() for x in obtenu] != q["sortie"]:
                    pb.append(f"{nom} q{i} : sortie réelle {obtenu} différente de la sortie déclarée {q['sortie']}")
    finally:
        if c:
            c.close()
            supprimer_schema(sc, schema)
    return nb, pb


def selftest(code, numero=None):
    sc, echecs = sys_conn(), 0
    racine = E.dossier(code)
    if numero:
        liste = [lab(code, numero)]
    else:
        liste = [Lab(code, f) for f in sorted((racine / "labs").glob("*/lab.toml"))]
        for f in sorted((racine / "examens").glob("exam*.toml")):
            liste += examen(code, f.stem[4:])["labs"]
        if (racine / "diagnostic").exists():
            liste += diagnostic(code)["labs"]
    for x in liste:
        pb = selftest_lab(x, sc)
        print(f"[{'ECHEC' if pb else 'OK   '}] {x.schema:<12} {x.titre[:52]:<52} {len(x.cas)} cas, {x.nb_verifs()} vérifs")
        for t in pb:
            print("        - " + t)
        echecs += bool(pb)
    if not numero:
        nb, pb = selftest_quiz(code, sc)
        print(f"[{'ECHEC' if pb else 'OK   '}] {code} : {nb} questions contrôlées")
        for t in pb:
            print("        - " + t)
        echecs += bool(pb)
    sc.close()
    return echecs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    codes = [sys.argv[1]] if len(sys.argv) > 1 else [m["code"] for m in E.toutes()]
    total = sum(selftest(c, sys.argv[2] if len(sys.argv) > 2 else None) for c in codes)
    print(f"\nTOTAL : {total} échec(s)")
    sys.exit(1 if total else 0)
