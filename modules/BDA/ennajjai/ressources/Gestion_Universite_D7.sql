-----create table departement-----
---suppression de table si il exists avec les dependances
Drop table if exists Departement CASCADE CONSTRAINTS;
---creation de table
create table departement(
id_dept int primary key ,
nom_dept varchar(100) NOT NULL
);
---visualiser la table 
DESC  Departement;

------------------------CREATE TABLE ETUDIANT
Drop table if exists Etudiant CASCADE CONSTRAINTS;
Create table Etudiant(
id_etudiant int primary key,
nom varchar(50),
prenom varchar(50),
date_naissance date,
id_dept int,
Constraint FK_id_dept FOREIGN key(id_dept) REFERENCES Departement(id_dept)
);

Desc Etudiant;

----------------create table cours-----
Drop table if exists Cours CASCADE CONSTRAINTS;
Create table Cours(
id_cours int primary key,
nom_cours varchar(100) not null,
Credit int check (credit >0)
);

Desc Cours;

------create table inscription
Drop table if exists Inscription CASCADE CONSTRAINTS;

create table Inscription(
id_etudiant int,
id_cours int,
note DECIMAL(4,2),
Primary key (id_etudiant,id_cours),
Foreign key (id_cours) references Cours(id_cours),
Foreign key (id_etudiant) references Etudiant(id_etudiant)
);

Desc Inscription;

-------------------------------insertion
INSERT INTO Departement VALUES (1, 'Informatique'), (2, 'Mathématiques');
INSERT INTO Etudiant VALUES (1001, 'Ali', 'Amine', TO_DATE('2000-05-14', 'YYYY-MM-DD'), 1);
INSERT INTO Etudiant VALUES(1002, 'Sara', 'El Idrissi', TO_DATE('1999-09-21', 'YYYY-MM-DD'), 2),
(1003, 'Yassine', 'Haddad', TO_DATE('2001-02-11', 'YYYY-MM-DD'), 1);
INSERT INTO Cours VALUES
(10, 'Bases de Données', 5),
(11, 'Algèbre', 4),
(12, 'Programmation', 6);
INSERT INTO Inscription VALUES
(1001, 10, 14.5),
(1001, 12, 16.0),
(1002, 11, 13.0),
(1003, 10, 15.0);

---------------------------------------------------------
----------a) Afficher tous les étudiants
select * from Etudiant;
--------b) Afficher le nom et prénom des étudiants du département Informatique
select * from etudiant where id_dept =(select id_dept from departement where nom_dept='Informatique');
---sol2
select e.nom, e.prenom from departement d join etudiant e on d.id_dept= e.id_dept
where d.nom_dept='Informatique'
---sol3
SELECT nom, prenom
FROM Etudiant 
JOIN Departement 
USING (id_dept)
WHERE nom_dept = 'Informatique';
------c) Afficher les étudiants ayant obtenu une note supérieure à 15
select * from etudiant where id_etudiant in (select id_etudiant from inscription where note > 15);
---sol2
SELECT nom, prenom
FROM Etudiant
JOIN Inscription USING (id_etudiant)
WHERE note > 15;
--sol3
SELECT e.nom, e.prenom, i.note
FROM Etudiant e
JOIN Inscription i  ON e.id_etudiant = i.id_etudiant
WHERE i.note > 15;
 
---------Fonctions d’agrégation
---a) Moyenne des notes par cours
select c.nom_cours,AVG(i.note) AS Moyenne
from Cours c 
Join Inscription i on c.id_cours =i.id_cours
Group by c.nom_cours;
-----b) Nombre d’étudiants par département
select d.nom_dept , count(e.id_etudiant) as nombre
from departement d 
join etudiant e using(id_dept) 
group by d.nom_dept;
------
select d.nom_dept, COUNT(e.id_etudiant) AS nombre_etudiants

from Departement d

JOIN Etudiant e

    ON d.id_dept = e.id_dept

GROUP BY d.id_dept, d.nom_dept; 
 
 
 
 
 --------------------------------
 SELECT e.nom, d.nom_dept
FROM Etudiant e
JOIN Departement d
    ON e.id_dept = d.id_dept;
    
    --------
SELECT e.nom, d.nom_dept
FROM Etudiant e
JOIN Departement d
    USING (id_dept);
    
------sous requete :
----🔹 6. Sous-requêtes
---a) Étudiants ayant une note supérieure à la moyenne générale
select * from etudiant where id_etudiant in (
  select id_etudiant from inscription where note>(select AVG(note) from inscription));
----sol2
SELECT e.nom, e.prenom, i.note FROM Etudiant e
JOIN Inscription i USING (id_etudiant)
WHERE i.note > ( SELECT AVG(note) FROM Inscription);
 
----7. Vues
-----Créer une vue affichant les moyennes de chaque étudiant
create or replace view moyenne_etudiant as
select AVG(i.note)as moyenne, e.nom,e.prenom from inscription i
Join etudiant e on e.id_etudiant =i.id_etudiant
group by e.id_etudiant,e.nom,e.prenom;

--appel vue
select * from moyenne_etudiant;

-------8. Mise à jour et suppression
---a) Modifier la note de l’étudiant Ali Amine pour le cours 10
select * from etudiant;
select * from inscription;
select * from departement;
update inscription i 
set i.note = 16
where id_cours =10 
AND id_etudiant in (select id_etudiant from etudiant where  nom ='Ali' and prenom='Amine');
----b) Supprimer les étudiants du département Mathématiques
delete from etudiant where id_etudiant 
in(select id_etudiant from departement where nom_dept= 'Mathématiques');

-- ==violation de contrainte (SYS.SYS_C008648) d'intégrité - enregistrement fils existant

---- 9. Gestion des privilèges (optionnel – si tu utilises Oracle ou PostgreSQL)
CREATE USER enseignant IDENTIFIED BY '1234';
GRANT SELECT, INSERT ON Etudiant TO enseignant;


--10. Questions de réflexion
--1. Quelle est la différence entre une clé primaire et une clé étrangère ?
Une clé primaire (PRIMARY KEY) permet d'identifier chaque ligne d'une table de manière unique. Elle ne peut pas contenir de doublons ni de valeurs NULL.
Une clé étrangère (FOREIGN KEY) permet d'établir une relation entre deux tables en référençant une clé primaire ou une clé unique d'une autre table.
--2. Pourquoi utiliser des contraintes dans une base de données ?
Les contraintes permettent de garantir l'intégrité, la cohérence et la validité des données. Elles empêchent l'insertion ou la modification de données qui ne respectent pas les règles définies.
Les principales contraintes sont :
- PRIMARY KEY : garantit l identification unique de chaque ligne.
- FOREIGN KEY : garantit la cohérence des relations entre les tables.
- NOT NULL : interdit les valeurs nulles.
- UNIQUE : interdit les doublons sur les colonnes concernées.
- CHECK : impose une condition sur les valeurs.

--3. Quelle est la différence entre une vue et une table ?
Une table stocke directement les données dans la base de données,
tandis qu'une vue est une requête SQL enregistrée qui permet de présenter des données provenant d'une ou de plusieurs tables.
--4. Quelle est la fonction de la clause GROUP BY ?
La clause GROUP BY permet de regrouper les lignes ayant une même valeur dans une ou plusieurs colonnes, afin d'effectuer des calculs sur chaque groupe à l'aide de fonctions d'agrégation comme AVG(), COUNT(), SUM(), MIN() et MAX().
