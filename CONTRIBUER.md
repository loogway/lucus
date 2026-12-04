# Contribuer

Chaque version d'un module appartient à un professeur et vit dans son propre dossier. Deux personnes qui travaillent
sur deux professeurs ne modifient donc jamais les mêmes fichiers.

## Une seule fois

```
git clone https://github.com/loogway/etudes.git
cd etudes
git config core.hooksPath outils/hooks
```

La dernière ligne lance la vérification automatiquement avant chaque commit.

## Ajouter la version de ton professeur

```
git switch -c poo-nom-du-prof                       1. une branche à toi
python outils/nouveau.py POO "Prénom NOM"           2. les dossiers et les modèles
                                                    3. copie les documents du prof dans ressources/
python plateforme/extraire.py                       4. leur texte, pour rédiger (pip install pypdfium2)
                                                    5. écris parcours.toml puis contenu/<id>.toml
python outils/nouveau.py --equivalences POO_NOM     6. les chapitres qui correspondent chez l'autre prof
python outils/verifier.py                           7. doit finir par « 0 erreur(s) »
git add modules/POO && git commit -m "POO : version de NOM"
git push -u origin HEAD                             8. puis ouvre une Pull Request sur GitHub
```

L'autre personne lit, essaie dans l'application (onglet Modules, « Choisir mes modules et mes profs »), puis accepte.

**Nouveau module :** `python outils/nouveau.py RESEAUX "Prénom NOM" --nom "Réseaux locaux" --semestre S5`, et retire-le de `modules/a_venir.toml`.

## Quand une version est finie

Elle reste dans l'application pour toujours. Ensuite, on ne fait que corriger une erreur ou ajouter un chapitre publié par le prof.

- **Ne change jamais un `id`** (version ou chapitre) : le progrès des étudiants y est attaché.
- Corriger la question d'un quiz la sort du carnet d'erreurs de ceux qui l'avaient ratée : c'est normal.
- Un professeur change son cours une autre année : corrige la version si c'est léger, sinon crée-en une nouvelle (`magouh-2027`).

## Ne mets jamais dans le dépôt

- ton progrès, tes notes, tes réponses (l'application les garde déjà ailleurs) ;
- le travail ou le nom d'un autre étudiant (rapports, captures de conversation) ;
- des vidéos, des logiciels, des clés de licence, des mots de passe ;
- des chemins de ton PC.

`outils/verifier.py` en bloque la plupart, pas tout : relis `git status` avant d'envoyer.

## Écrire une bonne fiche

Modèle : `modules/POO/magouh/contenu/POO-3.5.toml`.

| Champ | Contenu |
|---|---|
| `a_retenir` | l'idée du chapitre en 1 à 3 phrases |
| `fiche` | le cours expliqué simplement, avec la page du PDF pour chaque titre |
| `memo` | 5 à 8 points courts à retrouver de mémoire |
| `pieges` | les confusions fréquentes |
| `quiz` | 5 à 10 questions ; `bonne` = numéro de la bonne réponse, à partir de 1 |

Mise en page de `fiche` (du texte simple, l'application fait le reste) :

- **titre** : une ligne collée à gauche, en capitales, avec la page `(p. 12-14)` ;
- **contenu** : 3 espaces au début de la ligne ;
- **tableau** : des colonnes alignées, séparées par au moins 2 espaces ;
- **étapes** : `1. `, `2. ` ; **code** : tel quel ;
- **encadrés** : une ligne qui commence par `L'IMAGE :`, `Piège :`, `RÈGLE :` ou `POUR T'ENTRAÎNER :`.

Règles de fond :

- suivre le cours du prof, et dire clairement ce qui est un complément ;
- chaque affirmation se retrouve dans le document, à la page indiquée ;
- des mots simples, une image concrète, un exemple ;
- des mauvaises réponses crédibles, et à peu près de la même longueur que la bonne ;
- le code a été exécuté.

### Se faire aider par une IA

Donne-lui ce fichier, `extraits/<document>.txt` et une fiche existante comme modèle, par exemple :

> Lis CONTRIBUER.md et modules/POO/magouh/contenu/POO-3.5.toml. À partir de extraits/…, propose parcours.toml
> pour cette version, puis écris les fiches une par une dans le même format. N'invente rien qui ne soit pas dans le
> cours sans l'écrire comme complément. À la fin, lance python outils/verifier.py.

**Relis toujours avec le PDF à côté.** Une erreur dans une fiche, c'est un camarade qui se trompe à l'examen.

## Le code de l'application

| Fichier | Rôle |
|---|---|
| `plateforme/app.py` | serveur local et pages |
| `plateforme/app.html` | l'interface |
| `plateforme/etudes.py` | modules, versions, profil privé, maîtrise et oubli, planning |
| `plateforme/pratique.py` | labs, examens blancs, mémos, recherche |
| `plateforme/labs.py` | correction sur Oracle ; `python plateforme/labs.py BDA` rejoue toutes les solutions |
| `plateforme/fiche.py` | mise en page des fiches |
| `plateforme/extraire.py` | texte des documents |
| `plateforme/config.toml` | calendrier de l'école (sessions, jours fériés, périodes) |

Pour essayer sans toucher à ton vrai progrès (PowerShell) :

```
$env:ETUDES_DONNEES = "$env:TEMP\etudes_test"; $env:ETUDES_PORT = 8790; python plateforme/app.py
```

Attention : les labs Oracle, eux, utilisent les mêmes schémas (LAB01, LAB02...) que ta vraie application.
