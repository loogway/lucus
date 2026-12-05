# Lucus

**La plateforme de révision pour étudiants.** Des cours clairs, des quiz, des labs, des examens blancs et un planning, au même endroit.

Lucus est gratuit, fonctionne sur ton PC sans compte, et s'enrichit grâce aux étudiants qui l'utilisent.

## Ce que fait Lucus

- **Des cours faciles à lire** : des fiches courtes, avec le document du professeur ouvert à la bonne page.
- **Un apprentissage actif** : lire, se rappeler sans regarder, passer le quiz, pratiquer.
- **Plusieurs professeurs par module** : choisis le tien, change quand tu veux, compare deux explications.
- **Un carnet d'erreurs** : les questions ratées reviennent jusqu'à ce qu'elles soient acquises.
- **Un planning automatique** : il s'adapte à tes examens, à ton temps et à ton avancement.
- **Des examens blancs** chronométrés et notés sur 20.
- **Une vie privée respectée** : ton progrès et tes notes restent sur ton PC.

## Modules disponibles

| Module | Contenu |
|---|---|
| Administration UNIX | 10 chapitres, 81 questions |
| Administration réseau sous Windows | 8 chapitres, 61 questions |
| Bases de données avancées (PL/SQL) | 22 chapitres, 108 questions, 42 labs |
| Administration de bases de données Oracle | 8 chapitres, 59 questions |
| Conception et programmation orientées objet | 17 chapitres, 77 questions |

Ton module ou ton professeur n'y est pas ? [Ajoute-le](CONTRIBUER.md).

## Installer (Windows)

1. Installe [Python 3.11 ou plus récent](https://www.python.org/downloads/) en cochant « Add python.exe to PATH ».
2. Récupère le dossier : `git clone https://github.com/loogway/lucus.git`
3. Double-clique sur **LUCUS.bat**. La première fois, choisis tes modules et tes profs.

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

Le dossier privé est `%LOCALAPPDATA%\Lucus` (onglet Environnement, « Mes données »).

## Ajouter un module ou un professeur

Voir [CONTRIBUER.md](CONTRIBUER.md).

## Droits

Les documents dans `ressources/` appartiennent à leurs professeurs. Ce dépôt est **privé**, entre étudiants :
ne le rends pas public et ne redistribue pas ces documents sans leur accord. Les fiches peuvent contenir des erreurs : en cas de doute, le cours du prof a raison.
