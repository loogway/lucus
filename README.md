# Lucus

Plateforme de révision locale : fiches de cours, quiz, labs, examens blancs et planning, réunis dans une seule application qui tourne sur le PC, sans compte.

Projet privé, en cours de développement. Ce document sert de point d'entrée pour les personnes qui travaillent dessus.

## Fonctionnement

- **Fiches** : résumés courts par chapitre, liés au document du professeur (ouvert à la bonne page).
- **Méthode d'étude** : lecture, rappel sans regarder, quiz, puis pratique.
- **Plusieurs professeurs par module** : l'utilisateur choisit le sien, peut changer à tout moment et comparer deux versions d'un même chapitre.
- **Carnet d'erreurs** : les questions ratées reviennent jusqu'à être acquises.
- **Planning** : généré automatiquement à partir des dates d'examen, du temps disponible et de l'avancement.
- **Examens blancs** : chronométrés, notés sur 20.
- **Données locales** : progrès et notes restent sur le PC de l'utilisateur, rien n'est envoyé ailleurs.

## Contenu actuel

| Module | Chapitres | Questions | Labs |
|---|:---:|:---:|:---:|
| Administration UNIX | 10 | 81 | – |
| Administration réseau sous Windows | 8 | 61 | – |
| Bases de données avancées (PL/SQL) | 22 | 108 | 42 |
| Administration de bases de données Oracle | 8 | 59 | – |
| Conception et programmation orientées objet | 17 | 77 | – |
| **Total** | **65** | **386** | **42** |

## Lancer le projet

**Windows**

1. Installer [Python 3.11 ou plus récent](https://www.python.org/downloads/), en cochant « Add python.exe to PATH ».
2. Cloner le dépôt :
   ```
   git clone https://github.com/loogway/lucus.git
   ```
3. Lancer `LUCUS.bat`. Au premier démarrage, choisir les modules et les professeurs.

**Mise à jour** : onglet *Environnement*, « Chercher une mise à jour », ou `git pull`. Les données de progression ne sont pas modifiées.

**Mac / Linux** : `python3 plateforme/app.py`. Prévu, mais pas encore testé.

### Labs SQL (facultatif)

Les labs sont corrigés sur une base Oracle locale. Le reste de l'application fonctionne sans.

- Oracle Database XE 21c
- `python -m pip install oracledb`
- Variable d'environnement `ORACLE_SYSTEM_PWD`

L'onglet *Environnement* guide la configuration.

## Organisation des données

| Partagé (dans ce dépôt) | Privé (sur le PC de l'utilisateur) |
|---|---|
| `modules/<MODULE>/<prof>/` : fiches, quiz, labs, documents du prof | progrès, notes, réponses, carnet d'erreurs |
| `plateforme/` : l'application | modules et profs choisis, dates d'examen, temps d'étude |
| `outils/` : création et vérification du contenu | dossiers de cours locaux |

Les données privées sont stockées dans `%LOCALAPPDATA%\Lucus` (onglet *Environnement*, « Mes données »).

## Ajouter un module ou un professeur

La procédure est décrite dans [CONTRIBUER.md](CONTRIBUER.md).

## Droits et précautions

- Les documents dans `ressources/` appartiennent à leurs professeurs.
- Le dépôt doit rester privé. Ne pas le rendre public ni redistribuer ces documents sans l'accord des professeurs.
- Les fiches peuvent contenir des erreurs. En cas de doute, le cours du professeur fait foi.
