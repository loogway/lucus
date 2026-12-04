# Études

Une application pour apprendre ses cours et réviser ses examens, module par module et **professeur par professeur**.
Elle tourne sur ton PC, sans compte et sans Internet.

- **Chaque chapitre** : lire la fiche, se rappeler sans regarder, passer le quiz, faire les labs.
- **Ton prof, ton cours** : un module peut avoir plusieurs versions. Tu choisis ton professeur, tu peux en changer, et voir comment l'autre explique le même chapitre.
- **Tes erreurs reviennent** jusqu'à ce que tu les réussisses deux jours différents.
- **Un planning** recalculé chaque jour d'après tes dates d'examen et ce que tu as vraiment fait.
- **Ton progrès est privé** : il reste dans un dossier de ton PC, hors du dépôt. Rien n'est envoyé.

## Installer (Windows)

1. Installe [Python 3.11 ou plus récent](https://www.python.org/downloads/) en cochant « Add python.exe to PATH ».
2. Récupère le dossier : `git clone https://github.com/loogway/etudes.git`
3. Double-clique sur **ETUDES.bat**. La première fois, choisis tes modules et tes profs.

Mettre à jour : onglet **Environnement**, « Chercher une mise à jour » (ou `git pull`). Ton progrès n'est pas touché.

Sur Mac ou Linux : `python3 plateforme/app.py` (prévu pour, mais pas encore testé).

### Seulement pour les labs SQL (facultatif)

Les labs sont corrigés sur une base Oracle installée sur ton PC : Oracle Database XE 21c, puis
`python -m pip install oracledb` et la variable `ORACLE_SYSTEM_PWD` (l'onglet Environnement te guide).
Tout le reste marche sans.

## Où sont les choses

| Partagé (dans ce dépôt) | Privé (sur ton PC) |
|---|---|
| `modules/<MODULE>/<prof>/` : fiches, quiz, labs, documents du prof | progrès, notes, réponses, carnet d'erreurs |
| `plateforme/` : l'application | modules et profs choisis, dates d'examen, temps d'étude |
| `outils/` : créer et vérifier du contenu | dossiers de cours de ton PC |

Le dossier privé est `%LOCALAPPDATA%\Etudes` (onglet Environnement, « Mes données »).

## Ajouter un module ou un professeur

Voir [CONTRIBUER.md](CONTRIBUER.md).

## Droits

Les documents dans `ressources/` appartiennent à leurs professeurs. Ce dépôt est **privé**, entre étudiants :
ne le rends pas public et ne redistribue pas ces documents sans leur accord. Les fiches peuvent contenir des erreurs : en cas de doute, le cours du prof a raison.
