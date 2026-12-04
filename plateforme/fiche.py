"""Transforme le texte aligné d'une fiche en sections et blocs que l'interface affiche proprement.

analyser(texte, langage) -> [{"titre", "ref", "pages", "blocs": [...]}]
Blocs : p (paragraphe), note (image, piège, règle...), sous (sous-titre), li, ol, table, code, pre (dessin), rang (éléments côte à côte).
Rien n'est perdu : « python fiche.py » vérifie que chaque mot de chaque fiche se retrouve dans le résultat.
"""
import re, sys
from collections import Counter
from functools import lru_cache

REF = re.compile(r"\s*\(((?:p|d)\.\s?\d[^()]*)\)")
NOTES = [("image", r"L'IMAGE|L'IDÉE|ANALOGIE"), ("piege", r"PIÈGES?\b|ATTENTION|NE PAS CONFONDRE|À NE PAS"),
         ("regle", r"RÈGLES?( D'OR)?( \(|\s*:)|À RETENIR|ASTUCE|MÉTHODE\s*:"), ("exo", r"POUR T'ENTRAÎNER|ENTRAÎNE"),
         ("info", r"SOURCE\b|NUMÉROS DE PAGE|POIDS FORT|REMARQUE|NUANCE|IMPORTANT")]
SQL = (r"(CASE(\s+\w+)?$|CREATE\s+\[|SELECT\b.*(FROM|INTO|,|$)|INSERT\s+INTO|UPDATE\s+[\w.]+\s*(SET|$)|DELETE\s+FROM|MERGE\s+INTO|CREATE\s+(OR|TABLE|USER|VIEW|SEQUENCE|INDEX|TABLESPACE|"
       r"DATABASE|PROFILE|ROLE|TRIGGER|PFILE|SPFILE|TYPE|GLOBAL|PUBLIC|UNDO|TEMPORARY)\b|ALTER\s+(TABLE|DATABASE|SYSTEM|USER|SESSION|TABLESPACE|TRIGGER|VIEW|PACKAGE|PROFILE)\b|"
       r"DROP\s+[A-Z]+|DECLARE\b|BEGIN\b|END\b[\s\w]*;|END\s+LOOP|LOOP\b|ELSE\b|ELSIF\b|EXCEPTION\s*($|--)|WHEN\s+\w+.*THEN|IF\s+.*THEN|FOR\s+\w+\s+IN\b|WHILE\s+.*LOOP|"
       r"EXIT(\s+WHEN|;)|OPEN\s+\w+.*;|FETCH\s+\w+.*;|CLOSE\s+\w+;|COMMIT;|ROLLBACK.*;|GRANT\s+\w+|REVOKE\s+\w+|DBMS_\w+\.|CURSOR\s+\w+|TYPE\s+\w+\s+IS|"
       r"(CREATE|PROCEDURE|FUNCTION|PACKAGE|TRIGGER)\s+\w+.*(IS|AS|\()|RETURN\s+[\w(:].*;|RAISE\b.*;|PRAGMA\b|ACCEPT\s+\w+|SET\s+(SERVEROUTPUT|VERIFY)\b|STARTUP\b|SHUTDOWN\b|"
       r"[\w.()]+\s*:=\s*.+;|FROM\s+[A-Za-z_$]+(\s|;|$)|WHERE\s+\w+.*[=<>;]|ORDER\s+BY|GROUP\s+BY|VALUES\s*\(|CONNECT\s+\S+|EXECUTE\s+\w+|EXEC\s+\w+|"
       r"[a-z]\w*\s+(CONSTANT\s+)?(NUMBER|VARCHAR2|DATE|BOOLEAN|INTEGER|PLS_INTEGER|[\w.]+%(ROW)?TYPE)\b.*;)")
JAVA = (r"(public|private|protected|abstract|final|static|class|interface|enum|import|package|return|super|this|@Override|try|catch|finally|throw|for\s*\(|while\s*\(|"
        r"if\s*\(|else\b|switch\s*\().*[;{})]|[}\])]+\s*;?\s*(//.*)?$|//|[\w.<>\[\]]+\s+\w+\s*(=.*)?;|[\w.]+\(.*\)\s*;|.*;\s*//|System\.|int\s|void\s|@\w+$|.*\{\s*(//.*)?$")
CMD = (r"(sudo|ls|cd|cp|mv|rm|mkdir|rmdir|cat|touch|chmod|chown|chgrp|umask|ps|top|htop|kill|killall|pkill|jobs|bg|fg|pstree|ping|ssh|scp|ip|ss|apt|apt-get|dnf|pacman|"
       r"systemctl|journalctl|useradd|adduser|usermod|userdel|groupadd|groupdel|passwd|chage|getent|id|su|mount|umount|showmount|exportfs|df|du|lsblk|fdisk|mkfs\S*|blkid|"
       r"crontab|cron|at|tar|grep|find|head|tail|less|more|nano|vim?|echo|export|bash|sh|smbclient|smbpasswd|testparm|pdbedit|ldap\w+|slap\w+|dpkg\S*|ufw|netplan|hostnamectl|"
       r"hostname|ipconfig|tracert|nslookup|arp|net|netsh|gpupdate|gpresult|dcpromo|ntdsutil|repadmin|dcdiag|netdom|whoami|nltest|route|getmac|sqlplus|lsnrctl|dbca|orapwd|"
       r"javac?|quota\w*|edquota|setquota|alias|history|man|pwd|wc|sort|ln|stat|file|which|whereis|free|uptime|uname|nice|renice|nohup|date|who|w|last|diff|sed|awk|cut|chsh|visudo|"
       r"lvcreate|vgcreate|pvcreate|lvextend|resize2fs|rsync|curl|wget|dig|host|nmap|traceroute|ifconfig|mdadm)")
VERBE_NOM = r"(Get|Set|New|Remove|Add|Install|Uninstall|Enable|Disable|Test|Start|Stop|Restart|Import|Export|Move|Rename|Join|Unlock|Search|Invoke|Update)-[A-Z]\w+"


def technique(s, lg):
    """Cellule à écrire en police de code : commande, chemin, option, identifiant."""
    s = s.strip()
    return bool(s) and (est_code(s, lg) or bool(
        re.match(r"(~?/[\w.~-]\S*$|[A-Z]:\\|\.{1,2}/|\\\\\w|-{1,2}[A-Za-z][\w-]*$|[%$&]\w|\w+[_$%]\w+\S*$|[\w.-]+\.(conf|txt|sh|dit|ora|log|so\S*)$|\d+\.\d+\.\d+|[\w.]+\(.*\)$)", s)
        or (not lg and re.fullmatch(rf"({CMD})", s))
        or (lg == "sql" and re.match(r"(ALTER|CREATE|DROP|SELECT|INSERT|UPDATE|DELETE|GRANT|V\$|DBA_)\b.*[;$]", s))))


def est_code(s, lg):
    s = s.strip()
    if not s or re.match(r"[A-ZÉÈÀ][a-zéèêà']+ .*[.!?]$", s) or re.match(r"[A-ZÉÈÀÊÎÔÇ' -]{3,}(\([^)]*\))? : ", s):
        return False
    if not lg and re.match(r"([a-zA-Z]\w+: \S|\[[\w$%]+\]$)", s):
        return True
    if re.match(r"(--|/\*)", s):
        return lg == "sql"
    if re.search(r"[a-z)]\.$", s) and ";" not in s and "(" != s[-1] and lg:
        return False
    if lg == "java":
        if re.search(r" : [a-zà-ÿ']+ [A-Za-zÀ-ÿ']+ ", s) and "//" not in s:
            return False
        return bool(re.match(JAVA, s))
    if re.match(SQL, s):
        return True
    if lg or re.search(r"\s(le|la|les|un|une|des|du|est|et|pour|dans)\s| : | = |->", s):
        return False
    return bool(re.match(rf"(({CMD})(?= )|{VERBE_NOM}|sudo |\$ |# )", s)) and not re.search(r"(^|\s)[a-z]*[éèêàçôî]", s)


DESSIN = re.compile(r"(\|--|`--|\+--|[│├└─┌┐▼▲]|^\s*\|\s|-{5,}|<\|-|\\_)")


def cellules(l):
    return [(m.start(), m.group().strip()) for m in re.finditer(r"\S+(?: \S+)*", l)]


def indent(l):
    return len(l) - len(l.lstrip())


def suite_phrase(avant, apres):
    """La ligne `apres` continue-t-elle la phrase de `avant` (retour à la ligne à l'intérieur d'une phrase) ?"""
    a, b = avant.rstrip(), apres.lstrip()
    if not a or not b:
        return False
    if a[-1] in ".!?:" and not a.endswith("..."):
        return False
    return len(a) > 60 and (b[0].islower() or b[0] in "(«,;:" or a[-1] in ",(" or re.search(r"\b(de|du|des|le|la|les|un|une|et|ou|à|en|par|pour|dans|sur|que|qui|AVEC|avec)$", a) is not None)


LG = [""]                              # langage de la fiche en cours d'analyse


def faire_table(lignes, entete=None):
    """Tableau si les colonnes sont alignées d'une ligne à l'autre, sinon None. `entete` : cellules déjà placées (ligne de titre)."""
    rangs = [cellules(l) for l in lignes]
    base = min(r[0][0] for r in rangs)
    compte = Counter(c for r in rangs for c, _ in r)
    if entete:
        compte.update(c for c, _ in entete)
    # colonnes = positions de début partagées par au moins 2 lignes (à 1 caractère près)
    cols = []
    for pos in sorted(compte):
        if pos == base or sum(compte.get(pos + k, 0) for k in (-1, 0, 1)) >= 2:
            if not cols or pos - cols[-1] > 2:
                cols.append(pos)
    if len(cols) < 2 or len(cols) > 6:
        return None

    def placer(r):
        out = [""] * len(cols)
        for pos, t in r:
            k = next((i for i in range(len(cols)) if abs(pos - cols[i]) <= 1), None)
            if k is None:                                   # cellule décalée : rattachée à la colonne qui la précède
                k = max(i for i in range(len(cols)) if cols[i] <= pos + 1)
                out[k] = (out[k] + "  " + t).strip()
                decales[0] += 1
            elif out[k]:
                out[k] += "  " + t
            else:
                out[k] = t
        return out
    decales = [0]
    tete = placer(entete) if entete else None
    if entete and tete is None:
        return None
    out = []
    for i, r in enumerate(rangs):
        x = placer(r)
        if x is None:
            return None
        if not x[0]:
            if i == 0 and not entete and sum(map(bool, x)) >= 2:
                tete = x
                continue
            if out and sum(map(bool, x)) == 1:                      # suite de la cellule du dessus
                for k, t in enumerate(x):
                    if t:
                        out[-1][k] = (out[-1][k] + " " + t).strip()
                continue
        out.append(x)
    pleines = sum(1 for x in out if sum(map(bool, x)) >= 2)
    if out and out[-1][0].endswith(" :") and not out[0][0].endswith(" :"):
        return None                                        # « Exemple : ... » sous le tableau : une phrase, pas une ligne
    if len(out) < 2 or pleines < 2 or pleines < len(out) * 0.7 or decales[0] > len(out) * 0.5:
        return None
    mono = []
    for k in range(len(cols)):
        pleins = [x[k] for x in out if x[k]]
        mono.append(bool(pleins) and sum(technique(x, LG[0]) for x in pleins) >= len(pleins) * 0.6)
    return {"t": "table", "entete": tete, "lignes": out, "mono": mono}


def blocs_de(lignes, lg, entete=None):
    """Lignes indentées d'une section -> blocs."""
    out, i, n = [], 0, len(lignes)
    while i < n:
        l = lignes[i]
        if not l.strip():
            i += 1
            continue
        ind = indent(l)
        j = i
        while j < n and lignes[j].strip():
            j += 1
        if i + 1 < j and re.search(r"\\_.*\\_", lignes[i + 1]):      # accolades dessinées sous une ligne : tout le dessin d'un bloc
            out.append({"t": "pre", "x": detabuler(lignes[i:j])})
            i = j
            continue
        cc = colonnes_code(lignes[i:j], lg) if lg else None
        if cc:
            out.append(cc)
            i = j
            continue
        # ---- dessin en caractères
        if DESSIN.search(l) and not re.match(r"\s*\d+\.", l) and not est_code(l, lg) or (i + 1 < n and re.search(r"(\|--|`--)", lignes[i + 1]) and not est_code(l, lg)):
            j = i + 1
            while j < n and lignes[j].strip() and (DESSIN.search(lignes[j]) or indent(lignes[j]) > ind):
                j += 1
            out.append({"t": "pre", "x": detabuler(lignes[i:j])})
            i = j
            continue
        # ---- code : la ligne et tout ce qui la suit en retrait ou qui ressemble à du code
        if est_code(l, lg):
            j = i + 1
            while j < n and (est_code(lignes[j], lg) or (lignes[j].strip() and indent(lignes[j]) > ind)
                             or (not lignes[j].strip() and j + 1 < n and est_code(lignes[j + 1], lg) and indent(lignes[j + 1]) >= ind and lg)
                             or (lg == "java" and re.match(r"\s*[})]", lignes[j]))):
                j += 1
            bloc = lignes[i:j]
            simples = [x for x in bloc if x.strip()]
            # « commande   explication » alignées : un tableau se lit mieux que du code
            tab = faire_table(simples) if not lg and len(simples) >= 2 and all(len(cellules(x)) >= 2 for x in simples) else None
            out += [tab] if tab else couper_code(bloc, lg)
            i = j
            continue
        # ---- étapes numérotées
        if re.match(r"\s*\d+[.)]\s", l):
            items, j = [], i
            while j < n and lignes[j].strip() and (indent(lignes[j]) > ind or re.match(r"\s*\d+[.)]\s", lignes[j])):
                m = re.match(r"\s*(\d+)[.)]\s+(.*)", lignes[j])
                if m and indent(lignes[j]) <= ind + 1:
                    items.append({"n": int(m[1]), "x": m[2], "sous": []})
                else:
                    items[-1]["sous"].append(lignes[j])
                j += 1
            for it in items:
                while it["sous"] and not est_code(it["sous"][0], lg) and len(cellules(it["sous"][0])) == 1 and not re.match(r"\s*\d+[.)]\s", it["sous"][0]):
                    it["x"] += " " + it["sous"].pop(0).strip()
                it["sous"] = blocs_de(it["sous"], lg) if it["sous"] else []
            out.append({"t": "ol", "items": items})
            i = j
            continue
        # ---- tableau : plus longue suite de lignes alignées
        j = i
        while j < n and lignes[j].strip() and not (j > i and (re.match(r"\s*\d+[.)]\s", lignes[j]) or DESSIN.search(lignes[j]))):
            j += 1
        tab = None
        premier = len(cellules(l)) >= 2
        if premier:
            for k in range(j, i + 1, -1):
                if len(cellules(lignes[k - 1])) < 2 and indent(lignes[k - 1]) <= ind:
                    continue
                tab = faire_table(lignes[i:k], entete if i == 0 else None)
                if tab:
                    break
        if tab:
            out.append(tab)
            if i == 0:
                entete = None
            i = k
            continue
        # ---- texte
        cel = [c[1] for c in cellules(l)]
        if premier and max(map(len, cel)) <= 60 and not any(re.search(r"^(->|<-|=|\(|puis\b|--|//)|(:|->|=|,|\.|;)$", x) for x in cel) and not re.match(r"[^:]{2,30} : ", cel[0]):
            if len(cel) % 2 == 0 and all(len(x) <= 24 for x in cel[::2]) and any(technique(x, lg) or re.fullmatch(r"[a-z][\w-]+", x) for x in cel[::2]) and "ou" not in cel:
                paires = [cel[k:k + 2] for k in range(0, len(cel), 2)]      # « commande  rôle    commande  rôle »
                if out and out[-1].get("paires"):
                    out[-1]["lignes"] += paires
                else:
                    out.append({"t": "table", "entete": None, "lignes": paires, "mono": [True, False], "paires": True})
                i += 1
                continue
            out.append({"t": "rang", "items": cel} if "ou" not in cel else {"t": "li", "ind": ind, "items": ["  ".join(cel)]})
            if out[-1]["t"] == "li":
                i += 1
                continue
            i += 1
            while i < n and lignes[i].strip() and indent(lignes[i]) > ind + 2 and len(cellules(lignes[i])) == 1 and not est_code(lignes[i], lg):
                out[-1]["items"][-1] += " " + lignes[i].strip()
                i += 1
            continue
        x = "  ".join(c[1] for c in cellules(l))
        i += 1
        while i < n and lignes[i].strip() and not est_code(lignes[i], lg) and not DESSIN.search(lignes[i]) and not re.match(r"\s*\d+[.)]\s", lignes[i]) \
                and ((indent(lignes[i]) > ind and not x.rstrip().endswith(":") and not re.match(r"\s*\d+ [A-Z]", lignes[i])) or suite_phrase(lignes[i - 1], lignes[i])):
            x += " " + "  ".join(c[1] for c in cellules(lignes[i]))
            i += 1
        x = re.sub(r"^- ", "", x)
        if out and out[-1]["t"] == "li" and out[-1]["ind"] == ind:
            out[-1]["items"].append(x)
        else:
            out.append({"t": "li", "ind": ind, "items": [x]})
    if entete:
        out.insert(0, {"t": "rang", "items": [t for _, t in entete]} if len(entete) > 1 else {"t": "li", "ind": -1, "items": [entete[0][1]]})
    return out


def colonnes_code(lignes, lg):
    """Plusieurs codes écrits côte à côte (IF | CASE | CASE) : un bloc par colonne."""
    tete = cellules(lignes[0])
    if len(lignes) < 3 or len(tete) < 2 or not all(est_code(x, lg) for _, x in tete):
        return None
    coupes = [c for c, _ in tete[1:]]
    for c in coupes:
        if any(l[max(0, c - 2):c].strip() for l in lignes) or sum(bool(l[c:].strip()) for l in lignes) < 3:
            return None
    bords = [0] + coupes + [None]
    cols = [detabuler([l[a:b] if l[a:b].strip() else "" for l in lignes]) for a, b in zip(bords, bords[1:])]
    return None if any(re.match(r"(--|//)", c) for c in cols) else {"t": "cols", "cols": cols, "titres": []}


def couper_code(bloc, lg):
    """Une ligne de code suivie, loin à droite, d'un commentaire en français : le commentaire passe en texte."""
    cel = [c[1] for c in cellules(bloc[0])]
    if len([x for x in bloc if x.strip()]) == 1 and len(cel) > 1 and re.search(r"\S {3,}\S", bloc[0].strip()):
        out = []
        for x in cel:
            code = not out or est_code(x, lg) or x.endswith(";") or re.match(r"(--|//|/\*)", x)
            if code and out and out[-1]["t"] == "code":
                out[-1]["x"] += "\n" + x
            elif not code and out and out[-1]["t"] == "li":
                out[-1]["items"][0] += "  " + x
            else:
                out.append({"t": "code", "x": x} if code else {"t": "li", "ind": -1, "items": [x]})
        return out
    lignes = []
    for l in detabuler(bloc).split("\n"):
        if len(l) > 80:                                    # on rapproche le commentaire, puis on passe à la ligne si c'est encore long
            l = re.sub(r"(\S) {3,}(?=(--|//|<-))", r"\1  ", l)
            m = re.match(r"(\s*)(.*\S)\s+((--|//) .*)$", l)
            if len(l) > 84 and m:
                lignes.append(m[1] + m[3])
                l = m[1] + m[2]
        lignes.append(l)
    return [{"t": "code", "x": "\n".join(lignes)}]


def detabuler(lignes):
    while lignes and not lignes[-1].strip():
        lignes = lignes[:-1]
    b = min((indent(l) for l in lignes if l.strip()), default=0)
    return "\n".join(l[b:].rstrip() for l in lignes)


def genre_note(s):
    u = s.upper()
    return next((g for g, m in NOTES if re.match(m, u)), None)


def titrer(s):
    """Ligne de titre -> (titre, référence de pages, texte qui suit, cellules à droite)"""
    cel = cellules(s)
    droite = []
    if len(cel) > 1 and not re.match(r"[:=]", cel[1][1]):
        droite, s = cel[1:], cel[0][1]
    s = re.sub(r" {2,}", " ", s.strip())
    ref = ""
    m = REF.search(s)
    if m and (m.start() < 75):
        ref, s = m[1], s[:m.start()] + s[m.end():]
    m = re.match(r"(.{2,80}?)\s(?:([:;])|(=))\s*(.*)$", s) or re.match(r"(.{2,80}?)(, )()(.*\D.*)$", s if ref and len(s) > 80 else "")
    if m and (("«" in m[1] and "»" not in m[1]) or m[1].count("(") > m[1].count(")")):
        m = None
    if m:
        titre, reste = m[1].strip(), ("= " if m[3] else "") + m[4].strip()
    else:
        titre, reste = s.rstrip(" :"), ""
    return titre, ref, reste, droite


def pages(ref):
    return [int(x) for x in re.findall(r"\d+", ref)][:1] if ref.startswith("p") else []


def analyser(texte, langage="", minuscule=None):
    LG[0] = langage
    lignes = [l.rstrip() for l in texte.strip("\n").split("\n")]
    paquets, cour = [], []
    for l in lignes + [""]:
        if l.strip():
            cour.append(l)
        elif cour:
            paquets.append(cour)
            cour = []
    sections = []

    def courante():
        if not sections:
            sections.append({"titre": "", "ref": "", "blocs": []})
        return sections[-1]

    for pq in paquets:
        if indent(pq[0]) > 0:                                # suite de la section précédente
            courante()["blocs"] += blocs_de(pq, langage)
            continue
        groupes = []                                         # [ligne de marge, lignes en retrait]
        for l in pq:
            if indent(l) == 0:
                if groupes and not groupes[-1][1] and (suite_phrase(groupes[-1][0], l) or (len(groupes[-1][0]) > 70 and not re.match(r"[A-ZÉÈÀ'L]{3,}|.{2,40} :", l))) and not est_code(l, langage):
                    groupes[-1][0] += " " + l
                else:
                    groupes.append([l, []])
            else:
                groupes[-1][1].append(l)
        for k, (tete, corps) in enumerate(groupes):
            g = genre_note(tete)
            if g:
                cel = re.sub(r" {2,}", "  ", tete)
                m = re.match(r"(.{3,60}?)\s*:\s+(.*)$", cel)
                if m and m[1].count("(") > m[1].count(")"):
                    m = None
                note = {"t": "note", "genre": g, "titre": m[1] if m else "", "x": m[2] if m else cel}
                while corps and not est_code(corps[0], langage) and len(cellules(corps[0])) == 1 and not re.match(r"\s*\d+[.)]\s", corps[0]):
                    note["x"] += ("\n" if note["x"][-1] in ".:!?" else " ") + corps.pop(0).strip()
                note["blocs"] = blocs_de(corps, langage) if corps else []
                if k == 0 and (len(groupes) > 1 or len(corps) > 3) and sections and sections[-1]["titre"] and corps:
                    sections.append({"titre": "", "ref": "", "blocs": []})
                courante()["blocs"].append(note)
                continue
            if est_code(tete, langage):
                courante()["blocs"].append({"t": "code", "x": "\n".join([tete] + corps)})
                continue
            titre, ref, reste, droite = titrer(tete)
            majus = sum(c.isupper() for c in titre) > sum(c.islower() for c in titre)
            est_titre = bool(corps) or majus or (reste and len(titre) < 45) or tete.rstrip().endswith(":")
            if not est_titre:
                courante()["blocs"].append({"t": "p", "x": re.sub(r" {2,}", "  ", tete)})
                continue
            if re.fullmatch(r"(ÉTAPE|PARTIE) \w+", titre, re.I):           # « ÉTAPE C   GROUPES ET UTILISATEURS » : un seul titre
                if droite:
                    titre, droite = titre + " : " + droite[0][1], droite[1:]
                elif 0 < len(reste) < 60:
                    titre, reste = titre + " : " + reste, ""
            if minuscule:
                titre = minuscule(titre)
            if k == 0:
                sections.append({"titre": titre, "ref": ref, "blocs": []})
                bl = sections[-1]["blocs"]
            else:
                bl = courante()["blocs"]
                bl.append({"t": "sous", "titre": titre, "ref": ref, "x": ""})
            if reste:
                while corps and suite_phrase(reste if len(reste) > 60 else tete, corps[0]) and not est_code(corps[0], langage):
                    reste += " " + corps.pop(0).strip()
                if est_code(reste, langage):
                    bl.append({"t": "code", "x": reste})
                elif k:
                    bl[-1]["x"] = reste
                else:
                    bl.append({"t": "p", "x": reste})
            if droite and corps:
                essai = blocs_de(corps, langage)
                if essai and essai[0]["t"] == "cols" and len(essai[0]["cols"]) == len(droite) + 1:
                    essai[0]["titres"] = [""] + [x for _, x in droite]
                    bl += essai
                    continue
            bl += blocs_de(corps, langage, droite or None) if corps else ([{"t": "li", "ind": 0, "items": ["  ".join(t for _, t in droite)]}] if droite else [])
    for s in sections:
        s["pages"] = pages(s["ref"])
    # une section sans titre au milieu de la fiche rejoint la précédente
    out = []
    for s in sections:
        if out and not s["titre"]:
            out[-1]["blocs"] += s["blocs"]
        else:
            out.append(s)
    return out


# ------------------------------------------------------------------ titres en minuscules, sigles gardés
SIGLES = set("""LDAP LDIF CIFS SMB NFS DHCP DNS DORA ARP UNC IPC SID RID PDC DSRM RODC NTDS FSMO GPO GPMC RAID LVM FHS UID GID PID PPID TTY STAT SSH SQL LDD LMD DML DDL
PGA SGA UGA MMAN LRU OMF SPFILE PFILE STARTUP SHUTDOWN COMMIT ROLLBACK SELECT INSERT UPDATE DELETE ARCHIVELOG NOARCHIVELOG CURSOR WHEN LOOP CASE INTO NULL WHERE FOR RECORD
INDEX NESTED TABLE VARRAY TYPE ROWTYPE UML UP XP MCD MLD MPD JVM JDK IHM DAO GAB TP POO AD DC CN DN OK ACL NTFS FAT CREATE ALTER DROP MERGE GROUP""".split())


COURANTS = set("CORRIGÉ OU FORCES CASSE RECUEIL AGIR PANNES SHELLS POOLS DOMINE PIÈGE RÉELLES CH CONF SMB_CONF ET À DE".split())


def faire_minuscule(textes):
    """Apprend des cours comment chaque mot s'écrit d'habitude : « fichiers », « Samba » ou « LDAP »."""
    formes = {}
    for t in textes:
        for l in t.split("\n"):
            crie = sum(c.isupper() for c in l) > sum(c.islower() for c in l)
            for w in re.findall(r"[^\W\d_]+", l):
                k = "bas" if w.islower() else "haut" if w.isupper() else "nom" if w.istitle() else w
                if not (k == "haut" and crie):
                    formes.setdefault(w.lower(), Counter())[k] += 1

    def f(titre):
        def mot(m):
            w, av, ap = m[0], titre[:m.start()][-1:], titre[m.end():][:1]
            v = w.lower()
            if w == "SMB" and ap == ".":
                return "smb"
            if w in COURANTS:
                return v
            if w == "SERVER":
                return "Server"
            if not w.isupper() or w in SIGLES or ap in "._/$" and ap or av in ("/", "_", "."):
                return w
            if len(w) == 1:
                return v if w in "ÀY" or ap in ("'", "-") and av != "" else w
            c = formes.get(v, Counter())
            mixte = max((k for k in c if k not in ("bas", "haut", "nom")), key=lambda k: c[k], default=None)
            if mixte and c[mixte] > max(c["bas"], c["nom"], 1):
                return mixte
            if c["nom"] > 2 and c["nom"] > c["bas"] * 2 and c["nom"] >= c["haut"]:
                return w.capitalize()
            if c["bas"] * 4 >= c["haut"] and (c["bas"] or len(w) >= 6 or re.search(r"[ÀÂÉÈÊÎÔÛÇŒ]", w)) or len(w) >= 8:
                return v
            return w
        t = re.sub(r"[^\W\d_]+", mot, titre)
        i = next((k for k, c in enumerate(t) if c.isalpha()), 0)
        return t if "/" in t[:1] else t[:i] + t[i:i + 1].upper() + t[i + 1:]
    return f


# ------------------------------------------------------------------ texte (recherche et contrôle)
def textes(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for x in o:
            yield from textes(x)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k == "n":
                yield f"{v}."
            elif k not in ("t", "genre", "ind", "pages", "mono", "paires"):
                yield from textes(v)


@lru_cache(None)
def sections(texte, langage=""):
    return analyser(texte, langage, minuscule())


def controle():
    import etudes as E
    perdu = nb = 0
    stat = Counter()
    for m in E.toutes():
        lg = m.get("langage", "")
        mini = minuscule()
        for c in m["chapitres"]:
            f = E.contenu(m["code"], c["id"]).get("fiche")
            if not f:
                continue
            nb += 1
            s = analyser(f, lg, mini)
            mots = lambda t: Counter(re.findall(r"\w+", t.casefold()))
            a, b = mots(f), mots(" ".join(textes(s)))
            if a != b:
                perdu += 1
                print("ÉCART", c["id"], dict(a - b), dict(b - a))
            for x in s:
                for y in x["blocs"]:
                    stat[y["t"]] += 1
    print(f"{nb} fiches, {perdu} écart(s)", dict(stat))


@lru_cache(None)
def minuscule():
    import etudes as E
    t = []
    for m in E.toutes():
        for c in m["chapitres"]:
            ct = E.contenu(m["code"], c["id"])
            t += [ct.get("fiche", ""), ct.get("a_retenir", "")] + ct.get("memo", []) + ct.get("pieges", []) + [q["q"] + "\n" + q.get("expl", "") for q in ct.get("quiz", [])]
    return faire_minuscule(t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    controle()
