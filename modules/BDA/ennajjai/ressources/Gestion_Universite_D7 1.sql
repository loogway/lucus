set serveroutput on;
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


'
-------------------Type de donnees 
------Typage en pl sql 
-- subtype : permet de definir un sous type a partir d'un type existant , avec eventuellement des contraintes
--%TYPE : permet de declarer une variable ayant le type d'une colonne ou d'une autre variable 
--%RowTYPE : permet de declarer un enregistrement contenant les champs correspondant a une ligne complete d'une table ou d'un curseur 

---SUBTYPE
SUBTYPE nom_sous_type is type_existant;
--exemple
DECLARE
   SUBTYPE type_note is number(4,2);
   v_note type_note  :=15.50;
BEGIN
   dbms_output.put_line('note :'||v_note);
END;
/

--exemple 2
DECLARE
   SUBTYPE type_note is PLS_integer RANGE 5..20;
   v_note type_note  :=15;
BEGIN
   dbms_output.put_line('note :'||v_note);
END;
/
---
DECLARE
   SUBTYPE type_note is number;
   v_note type_note  :=25;
BEGIN
   IF v_note BETWEEN 0 AND 20 THEN
      dbms_output.put_line('NOTE VALIDE');
   ELSE 
      dbms_output.put_line('NOTE INVALIDE');
    END IF ;
END;
/

SELECT LINE, TEXT
FROM USER_SOURCE
WHERE NAME = UPPER('NOM_PACKAGE')
  AND TYPE IN ('PACKAGE', 'PACKAGE BODY')
  AND UPPER(TEXT) LIKE '%SUBTYPE%'
ORDER BY TYPE, LINE;

------------------------------------%TYPE
nom_variable table.colonne%TYPE;

CREATE TABLE Etudiant (
    id_etudiant NUMBER(6),
    nom          VARCHAR2(50),
    prenom       VARCHAR2(50),
    date_naiss   DATE
);

----exemple avec %type
declare
    --v_nom VARCHAR2(50); solution basique 
   v_nom Etudiant.nom%TYPE;--- solution avec %TYPE
BEGIN
 SELECT NOM INTO v_nom FROM ETUDIANT WHERE ID_ETUDIANT=1001;
 DBMS_OUTPUT.PUT_LINE('Nom est :'||v_nom);
END;
/
------exemple avec plusieurs varibale
DESC Etudiant;
DECLARE
   v_id Etudiant.id_etudiant%TYPE;
   v_nom etudiant.nom%TYPE;
   v_prenom etudiant.prenom%TYPE;
   v_date_naissance Etudiant.DATE_NAISSANCE%TYPE;
BEGIN
  select id_etudiant, nom, prenom,date_naissance
  into v_id, v_nom, v_prenom,v_date_naissance
  from etudiant
  where id_etudiant =1001;
  
  DBMS_OUTPUT.PUT_LINE(  v_id || ' - ' || v_nom || '- ' || v_prenom ||'- ' || v_date_naissance );
END;
/
-------%
DECLARE 
    v_salaire Number(8,2);
    v_prime v_salaire%TYPE;  -- v_prime reprend le meme type de v_salaire
BEGIN
   v_salaire :=8000;
   v_prime := 1000;
   
    DBMS_OUTPUT.PUT_LINE(v_salaire + v_prime);
END;
/

------------------------------%ROWTYPE : declare un enregistrement representant une ligne complete
---- Contrairement a %TYPE , qui concerne une seule colonne ou variable , 
--%ROWTYPE concerne une structure composee de plusisuers champs.

nom_varaible table%ROWTYPE;--syntaxe
--exemple:
select * from etudiant where id_etudiant =1001;
DECLARE 
    V_etudiant Etudiant%ROWTYPE;
BEGIN 
     SELECT *
     into v_etudiant 
     FROM Etudiant
     where id_etudiant =5001;
     DBMS_output.put_line('ID :' ||V_etudiant.id_etudiant);
     DBMS_output.put_line('nom :' ||V_etudiant.nom);
     DBMS_output.put_line('prenom :' ||V_etudiant.prenom);
     DBMS_output.put_line('date_naissance :' ||V_etudiant.date_naissance);
EXCEPTION
     WHEN NO_DATA_FOUND THEN
     DBMS_output.put_line('ETUDIANT INTROUVABLE');
END;
/
-------
DECLARE
    -- 1. Définir un sous-type
    SUBTYPE type_note IS NUMBER;
    -- 2. Reprendre le type d'une colonne
    v_nom Etudiant.nom%TYPE;
    -- 3. Représenter une ligne complète
    v_etudiant Etudiant%ROWTYPE;
    -- Utiliser le sous-type
    v_note type_note := 15;
BEGIN
    SELECT *
    INTO v_etudiant
    FROM Etudiant
    WHERE id_etudiant = 1001;
    v_nom := v_etudiant.nom;
    DBMS_OUTPUT.PUT_LINE('Nom : ' || v_nom);
    DBMS_OUTPUT.PUT_LINE('Note : ' || v_note);
END;
/

---------------------------------------------------------------------RECORD
---- syntaxe general
DECLARE
    TYPE nom_type IS RECORD ( -- type : declare un nouveau type 
                              -- is record : recise qu'il s'agit d'un enregistrement compose de plusiseurs champs 
        champ1 type1,
        champ2 type2,
        champ3 type3
    );

    variable nom_type; -- declare une variable utilisant ce type 
BEGIN
    -- Instructions
    NULL;
END;
/

----------------------------------------------
DECLARE
        TYPE type_etudiant IS RECORD ( 
        id number,
        nom varchar2(50),
        prenom  varchar2(50),
        moyenne number(4,2)
    );
    v_etudiant type_etudiant;
BEGIN 
     v_etudiant.id :=1001;
     v_etudiant.nom :='alami';
     v_etudiant.prenom :='ali';
     v_etudiant.moyenne :=15.5;
     
      DBMS_output.put_line('ID :' ||V_etudiant.id);   variable.champ
     DBMS_output.put_line('nom :' ||V_etudiant.nom);
     DBMS_output.put_line('prenom :' ||V_etudiant.prenom);
     DBMS_output.put_line('moyenne :' ||V_etudiant.moyenne);

END;
/
------on reprends le meme exemple avec %TYPE
DECLARE
        TYPE type_etudiant IS RECORD ( 
        id etudiant.id_etudiant%TYPE,
        nom etudiant.nom%TYPE,
        prenom  etudiant.prenom%TYPE
         );
    v_etudiant type_etudiant;
BEGIN 
     select id_etudiant, nom, prenom
     into v_etudiant
     from etudiant 
     where id_etudiant=1001;
      DBMS_output.put_line('ID :' ||V_etudiant.id);   --variable.champ
     DBMS_output.put_line('nom :' ||V_etudiant.nom);
     DBMS_output.put_line('prenom :' ||V_etudiant.prenom);
     
END;
/
----La différence essentielle :
--- Avec RECORD, tu choisis les champs que tu veux.
- --Avec %ROWTYPE, la structure est dérivée d'une table, d'une vue ou d'un curseur.
--- Avec %TYPE, tu reprends le type d'un seul élément.

--------------------------------------------------------seance 27/10---------
set serveroutput on;
PROMPT 'creation d un nouveau employe'
prompt 'entrez les donnes de nouveau employe'
----demande des informations :
ACCEPT v_numero prompt 'Merci de sqisir le numero :'
ACCEPT v_nom prompt 'NOM : '
ACCEPT v_salaire prompt 'salaire'
accept v_date prompt 'DATE (DD/MM/YYYY)'
-----decalaration et initialisation des variables
DECLARE
      v_numero number(4) :=&v_numero;
      v_nom varchar(20) :='&v_nom';
      v_salaire number(10,2) :=&v_salaire;
      v_date date := to_date('&v_date','DD/MM/YYYY');
BEGIN
      DBMS_OUTPUT.PUT_LINE('NUMERO : '||V_NUMERO);
      DBMS_OUTPUT.PUT_LINE('nom : '||v_nom);
      DBMS_OUTPUT.PUT_LINE('salaire : '||v_salaire);
      DBMS_OUTPUT.PUT_LINE('date : '||v_date);
END;
/
--------------------------------------- ----------SUPPRESSION DES TABLES EXISTANTS
Drop table if exists E_TITRE CASCADE CONSTRAINTS;
Drop table if exists E_ENTROPOT CASCADE CONSTRAINTS;
Drop table if exists E_SERVICE CASCADE CONSTRAINTS;
Drop table if exists E_CLIENT CASCADE CONSTRAINTS;
Drop table if exists E_STOCK CASCADE CONSTRAINTS;
Drop table if exists E_COMMANDE CASCADE CONSTRAINTS;
Drop table if exists E_PRODUIT CASCADE CONSTRAINTS;
Drop table if exists E_EMPLOYE CASCADE CONSTRAINTS;
Drop table if exists E_LIGNE CASCADE CONSTRAINTS;

-----------------------------------
CREATE TABLE E_TITRE (
TITRE VARCHAR2(25)PRIMARY KEY
);
DESC E_TITRE
 
CREATE TABLE E_ENTROPOT (
NO NUMBER(7) PRIMARY KEY,
ADRESSE VARCHAR2(200),
VILLE VARCHAR2(30),
PAYS VARCHAR2(30),
CP_POSTAL VARCHAR2(5),
TELEPHONE VARCHAR2(25)
);
DESC E_ENTROPOT;
 
CREATE TABLE E_SERVICE (
NO NUMBER(7) PRIMARY KEY NOT NULL,
NOM VARCHAR2(50) NOT NULL
);
DESC E_SERVICE;
 
CREATE TABLE E_CLIENT (
NO NUMBER(7) PRIMARY KEY,
NOM VARCHAR2(50),
PRENOM VARCHAR2(25),
TELEPHONE VARCHAR2(25),
ADRESSE VARCHAR2(200),
VILLE VARCHAR2(30),
PAYS VARCHAR2(30),
CP_POSTAL VARCHAR2(5),
COMMENTAIRE VARCHAR2(200)
);
DESC E_CLIENT;
 
CREATE TABLE E_PRODUIT (
NO NUMBER(7) PRIMARY KEY,
NOM VARCHAR2(50),
DESCRIPTION VARCHAR2(200),
PRIX_CONSEILLE NUMBER(11,2)
);
DESC E_PRODUIT;
 
CREATE TABLE E_STOCK (
NO NUMBER(7) PRIMARY KEY,
PRODUIT_NO NUMBER(7),
ENTREPOT_NO NUMBER(7),
FOREIGN KEY (PRODUIT_NO) REFERENCES E_PRODUIT(NO),
FOREIGN KEY (ENTREPOT_NO) REFERENCES E_ENTROPOT(NO),
QTE_STOCK NUMBER(9),
STOCK_SECURITE NUMBER(9),
MAX_STOCK NUMBER(9),
DT_STOCK DATE
);
DESC E_STOCK;
 
CREATE TABLE E_EMPLOYE (
NO NUMBER(7) PRIMARY KEY,
NOM VARCHAR2(50),
PRENOM VARCHAR2(25),
DT_ENTREE DATE,
TITRE VARCHAR2(25),
FOREIGN KEY (TITRE) REFERENCES E_TITRE(TITRE),
SERVICE_NO NUMBER(7),
FOREIGN KEY (SERVICE_NO) REFERENCES E_SERVICE(NO),
COMMENTAIRE VARCHAR2(200),
SALAIRE NUMBER(11,2),
PCT_COMMISSION NUMBER(4,2)
);
DESC E_EMPLOYE;
 
CREATE TABLE E_COMMANDE (
NO NUMBER(7) PRIMARY KEY,
CLIENT_NO NUMBER(7),
FOREIGN KEY (CLIENT_NO) REFERENCES E_CLIENT(NO),
DATE_COMMANDE DATE,
DATE_LIVAISON DATE,
EMPLOYE_NO NUMBER(7),
FOREIGN KEY (EMPLOYE_NO) REFERENCES E_EMPLOYE(NO),
TOTAL NUMBER(11,2)
);
DESC E_COMMANDE;
 
CREATE TABLE E_LIGNE (
NO NUMBER(7) PRIMARY KEY,
COMMANDE_NO NUMBER(7),
FOREIGN KEY (COMMANDE_NO) REFERENCES E_COMMANDE(NO),
PRODUIT_NO NUMBER(7),
FOREIGN KEY (PRODUIT_NO) REFERENCES E_PRODUIT(NO),
PRIX NUMBER(11,2),
QUANTITE NUMBER(9)
);
DESC E_LIGNE;

-----LES INSERTIONS ---------------------------------------------
-------INSERTION
INSERT INTO E_TITRE VALUES ('Directeur');
INSERT INTO E_TITRE VALUES ('Chef de service');
INSERT INTO E_TITRE VALUES ('Employé');
INSERT INTO E_TITRE VALUES ('Technicien');
    SELECT * FROM E_TITRE;
 
 
INSERT INTO E_SERVICE VALUES (1, 'Informatique');
INSERT INTO E_SERVICE VALUES (2, 'Logistique');
INSERT INTO E_SERVICE VALUES (3, 'Commercial');
INSERT INTO E_SERVICE VALUES (4, 'Comptabilité');
   SELECT * FROM E_SERVICE;
INSERT INTO E_ENTROPOT VALUES (101, 'Zone industrielle Ain Sebaa', 'Casablanca', 'Maroc', '20000', '0522123456');
INSERT INTO E_ENTROPOT VALUES (102, 'Quartier industriel Agadir', 'Agadir', 'Maroc', '80000', '0528845123');
INSERT INTO E_ENTROPOT VALUES (103, 'Zone logistique Sidi Ghanem', 'Marrakech', 'Maroc', '40000', '0524432100');
     SELECT * FROM E_ENTROPOT;
 
INSERT INTO E_CLIENT VALUES (201, 'Benali', 'Sara', '0612345678', '12 rue Hassan II', 'Casablanca', 'Maroc', '20000', 'Client fidèle');
INSERT INTO E_CLIENT VALUES (202, 'El Fassi', 'Omar', '0678123456', '45 Bd Mohammed V', 'Rabat', 'Maroc', '10000', NULL);
INSERT INTO E_CLIENT VALUES (203, 'Zahraoui', 'Khalid', '0622334455', 'Lotissement El Amal', 'Agadir', 'Maroc', '80000', 'Livraison rapide souhaitée');
 SELECT * FROM E_CLIENT;
 
INSERT INTO E_PRODUIT VALUES (301, 'Ordinateur Portable', 'Laptop 15 pouces - i7', 9500.00);
INSERT INTO E_PRODUIT VALUES (302, 'Imprimante Laser', 'HP LaserJet multifonction', 2200.00);
INSERT INTO E_PRODUIT VALUES (303, 'Clavier Mécanique', 'Clavier RGB Azerty', 650.00);
INSERT INTO E_PRODUIT VALUES (304, 'Écran 24 pouces', 'Full HD - HDMI', 1200.00);
  SELECT * FROM E_PRODUIT;
  
INSERT INTO E_EMPLOYE VALUES (401, 'Amrani', 'Youssef', TO_DATE('2020-05-01', 'YYYY-MM-DD'), 'Directeur', 1, 'Directeur principal', 15000.00, 0.10);
INSERT INTO E_EMPLOYE VALUES (402, 'Haddad', 'Imane', TO_DATE('2021-03-15', 'YYYY-MM-DD'), 'Chef de service', 2, NULL, 10000.00, 0.05);
INSERT INTO E_EMPLOYE VALUES (403, 'Bouzid', 'Nadia', TO_DATE('2022-07-10', 'YYYY-MM-DD'), 'Employé', 3, NULL, 6000.00, 0.02);
INSERT INTO E_EMPLOYE VALUES (404, 'Karim', 'Hamza', TO_DATE('2019-01-20', 'YYYY-MM-DD'), 'Technicien', 2, 'Responsable maintenance', 7000.00, NULL);
   SELECT * FROM E_EMPLOYE;
   
INSERT INTO E_STOCK VALUES (501, 301, 101, 50, 10, 100, TO_DATE('2025-10-01', 'YYYY-MM-DD'));
INSERT INTO E_STOCK VALUES (502, 302, 102, 30, 5, 60, TO_DATE('2025-10-05', 'YYYY-MM-DD'));
INSERT INTO E_STOCK VALUES (503, 303, 103, 70, 15, 150, TO_DATE('2025-09-20', 'YYYY-MM-DD'));
INSERT INTO E_STOCK VALUES (504, 304, 101, 40, 10, 80, TO_DATE('2025-09-30', 'YYYY-MM-DD'));
 SELECT * FROM E_STOCK;
 
INSERT INTO E_COMMANDE VALUES (601, 201, TO_DATE('2025-10-10', 'YYYY-MM-DD'), TO_DATE('2025-10-15', 'YYYY-MM-DD'), 403, 14500.00);
INSERT INTO E_COMMANDE VALUES (602, 202, TO_DATE('2025-10-12', 'YYYY-MM-DD'), TO_DATE('2025-10-18', 'YYYY-MM-DD'), 402, 2200.00);
INSERT INTO E_COMMANDE VALUES (603, 203, TO_DATE('2025-10-20', 'YYYY-MM-DD'), TO_DATE('2025-10-25', 'YYYY-MM-DD'), 403, 650.00);
 SELECT * FROM E_COMMANDE;
 
INSERT INTO E_LIGNE VALUES (701, 601, 301, 9500.00, 1);
INSERT INTO E_LIGNE VALUES (702, 601, 304, 1200.00, 2);
INSERT INTO E_LIGNE VALUES (703, 602, 302, 2200.00, 1);
INSERT INTO E_LIGNE VALUES (704, 603, 303, 650.00, 1);
 SELECT * FROM E_LIGNE;
 
 ----------------------td pour les types ------- 
 set serveroutput on;
 DECLARE  
       nom_emp varchar2(20);
 BEGIN
     select nom into nom_emp from E_client where NO=201;
     DBMS_OUTPUT.PUT_LINE('le nom de client no 201 est ' ||nom_emp);
 END;
 /
-----exemple2 :
 set serveroutput on;
 DECLARE  
       --nom_emp varchar2(20);
       nom_emp E_client.nom%TYPE;
 BEGIN
     select nom into nom_emp from E_client where NO=201;
     DBMS_OUTPUT.PUT_LINE('le nom de client no 201 est ' ||nom_emp);
 END;
 /
 ----------------------
  set serveroutput on;
 DECLARE  
       nom_emp varchar2(20);
       prenom_emp varchar2(20);
 BEGIN
     select nom,prenom into nom_emp,prenom_emp from E_client where NO=201;
     DBMS_OUTPUT.PUT_LINE('le nom de client no 201 est ' ||nom_emp);
     DBMS_OUTPUT.PUT_LINE('le prenom de client no 201 est ' ||prenom_emp);
 END;
 /
------------------avec record
  set serveroutput on;
 DECLARE 
       Type T_emp is RECORD(
       nom_emp varchar2(20),
       prenom_emp varchar2(20));
       EMP T_emp;
 BEGIN
     select nom,prenom into EMP from E_client where NO=201;
     DBMS_OUTPUT.PUT_LINE('le nom de client no 201 est ' ||EMP.nom_emp);
     DBMS_OUTPUT.PUT_LINE('le prenom de client no 201 est ' ||EMP.prenom_emp);
 END;
 /
-----------------%rowtype
select * from E_client;
DECLARE
     EMP E_client%ROWTYPE;
BEGIN
     select * into EMP from E_client where no=201;
     DBMS_OUTPUT.PUT_line('le nom de client no 201 est ' ||EMP.nom);
     DBMS_OUTPUT.PUT_line('le prenom de client no 201 est ' ||EMP.prenom);
     DBMS_OUTPUT.PUT_line('le telephone de client no 201 est ' ||EMP.telephone);
     DBMS_OUTPUT.PUT_line('la ville de client no 201 est ' ||EMP.ville);
END;
/
-----------------
select * from E_client;
 set serveroutput on;
 DECLARE nom_emp varchar(20);
 BEGIN
    select nom into nom_emp from E_client where NO=901;
    dbms_output.put_line('le nom du client no 901 est ' ||nom_emp);
 END;
 /
 ----==> gestion d'exception
 
 ---------------------------
 DECLARE nom_emp varchar(20);
 BEGIN
    select nom into nom_emp from E_client where NO=201 or NO=202;
    dbms_output.put_line('le nom du client no  est ' ||nom_emp);
 END;
 /
-------=====> gestion de curseur pour ce probleme

--------------------------------------------tp
---Exercice 1 — Récupérer une seule information
--Objectif : utiliser une variable simple avec SELECT ... INTO.
--Écrire un bloc PL/SQL qui :
--1. Déclare une variable V_NOM de type VARCHAR2(30).
--2. Récupère le nom du client dont le numéro est 201.
--3. Affiche le message : Le nom du client est : Idrissi.
SET SERVEROUTPUT ON;
DECLARE
    V_NOM VARCHAR2(30);
BEGIN
    SELECT NOM INTO V_NOM
    FROM E_CLIENT
    WHERE NO = 201;
    DBMS_OUTPUT.PUT_LINE('Le nom du client est : ' || V_NOM);
END;
--Exercice 2 — Récupérer plusieurs colonnes
--Objectif : utiliser plusieurs variables dans une même instruction SELECT INTO
--Écrire un bloc PL/SQL qui :
--1. Déclare deux variables V_NOM et V_PRENOM.
--2. Récupère le nom et le prénom du client numéro 202.
--3. Affiche son nom et son prénom dans deux lignes différentes.
 --Travail supplémentaire : 
 --modifier le bloc pour récupérer également la ville du client et afficher les trois informations.

SET SERVEROUTPUT ON;
DECLARE
    V_NOM VARCHAR2(30);
    V_PRENOM VARCHAR2(30); 
    
BEGIN
    SELECT NOM, PRENOM
    INTO V_NOM, V_PRENOM
    FROM E_CLIENT
    WHERE NO = 202;
 
    DBMS_OUTPUT.PUT_LINE('Nom : ' || V_NOM);
    DBMS_OUTPUT.PUT_LINE('Prenom : ' || V_PRENOM);

END;
----------
--Exercice 3 — Utiliser un type RECORD
--Créer un type T_EMPLOYE à l’aide de TYPE ... IS RECORD, contenant les champs suivants :
---------- NOM_EMP
---------- PRENOM_EMP
---------- SALAIRE_EMP
--Déclarer une variable V_EMP de ce type.
--Écrire ensuite un bloc PL/SQL qui récupère 
--les trois informations de l’employé numéro 403 directement dans les champs de V_EMP, puis les affiche.
SET SERVEROUTPUT ON;
DECLARE
    TYPE T_EMPLOYE IS RECORD (
        NOM_EMP      E_EMPLOYE.NOM%TYPE,
        PRENOM_EMP   E_EMPLOYE.PRENOM%TYPE,
        SALAIRE_EMP  E_EMPLOYE.SALAIRE%TYPE
    );
    V_EMP T_EMPLOYE;
BEGIN
    SELECT NOM, PRENOM, SALAIRE INTO V_EMP
    FROM E_EMPLOYE
    WHERE NO = 403;
 
    DBMS_OUTPUT.PUT_LINE('Nom : ' || V_EMP.NOM_EMP);
    DBMS_OUTPUT.PUT_LINE('Prénom : ' || V_EMP.PRENOM_EMP);
    DBMS_OUTPUT.PUT_LINE('Salaire : ' || V_EMP.SALAIRE_EMP);
END;
/
--------------------------------Exercice 4 — 
Récupérer une ligne complète avec %ROWTYPE
Écrire un bloc PL/SQL qui :
1. Déclare une variable V_EMP avec E_EMPLOYE%ROWTYPE.
2. Récupère la ligne complète de l’employé numéro 401.
3. Affiche son numéro, son nom, son prénom et son salaire.
Question : quelle différence existe-t-il entre un RECORD défini manuellement et une variable déclarée avec %ROWTYPE ?
SET SERVEROUTPUT ON;
DECLARE
  V_EMP E_EMPLOYE%ROWTYPE;
BEGIN
  SELECT * INTO V_EMP
  FROM E_EMPLOYE
  WHERE NO = 401;
 
  DBMS_OUTPUT.PUT_LINE('Numéro : ' || V_EMP.NO);
  DBMS_OUTPUT.PUT_LINE('Nom : ' || V_EMP.NOM);
  DBMS_OUTPUT.PUT_LINE('Prénom : ' || V_EMP.PRENOM);
  DBMS_OUTPUT.PUT_LINE('Salaire : ' || V_EMP.SALAIRE);
END;
/
--------------------------------------------------------------------------------------
--Exercice 5 — Application à la table des commandes
--Notion : réutiliser la même technique sur une autre table.
--On considère la table E_COMMANDE, avec les colonnes NO_COMMANDE, DATE_COMMANDE, NO_CLIENT et MONTANT.
Écrire un bloc PL/SQL qui :
1. Déclare une variable de type E_COMMANDE%ROWTYPE.
2. Récupère la commande numéro 601.
3. Affiche son numéro, sa date, le numéro du client associé et son montant.
Question complémentaire : pourquoi %ROWTYPE est-il pratique pour récupérer toutes les colonnes d’une commande ?
select * from e_commande;
Declare  
v_commande E_COMMANDE%ROWTYPE;
begin
select * 
into v_commande from E_commande where NO=601;
dbms_output.put_line('Numéro de commande : '||v_commande.No);
dbms_output.put_line('Date de commande  : '||v_commande.DATE_COMMANDE);
dbms_output.put_line('NUMERO de client  : '||v_commande.CLIENT_NO);
dbms_output.put_line('Dmontant total  : '||v_commande.TOTAL);
 end;
/
SELECT * FROM E_COMMANDE;
----------------------------------Exercice 6 — Comprendre les erreurs de SELECT INTO
DECLARE
    V_COMMANDE E_COMMANDE%ROWTYPE;
BEGIN
    SELECT *
    INTO V_COMMANDE
    FROM E_COMMANDE
    WHERE NO_COMMANDE = -1;

    DBMS_OUTPUT.PUT_LINE(
        'Commande : ' || V_COMMANDE.NO_COMMANDE
    );
END;
/
Questions :
1. Quelle erreur risque de se produire si aucune commande ne correspond à ce numéro ?
2. Quelle exception Oracle faut-il intercepter ?
3. Modifier le bloc pour afficher Commande introuvable au lieu de laisser l’erreur s’afficher.
DECLARE
    V_COMMANDE E_COMMANDE%ROWTYPE;
BEGIN
    SELECT *
    INTO V_COMMANDE
    FROM E_COMMANDE
    WHERE NO = -1;
 
    DBMS_OUTPUT.PUT_LINE('Commande : ' || V_COMMANDE.NO);
 
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        DBMS_OUTPUT.PUT_LINE('Commande introuvable');
END;
/
-------------------------------------------------------------LES SRTUCTURES DE CONTROLES-----------------------------
DECLARE 
   X INTEGER :=20;
   Y INTEGER :=15;
BEGIN
   IF X < Y THEN 
   dbms_output.PUT_LINE( ' X EST INFERIEUR DE Y');
   ELSE
   dbms_output.PUT_LINE( ' Y EST INFERIEUR DE X');
   END IF;
END;
/
-------
DECLARE 
   NOTE NUMBER :=2;
BEGIN
   IF NOTE >= 10  THEN 
   dbms_output.PUT_LINE( 'ETUDIANT EST ADMIS');
   ELSE
   dbms_output.PUT_LINE( ' ETUDIANT EST NON ADMIS');
   END IF;
END;
/
-----------------------un système de classification des notes
DECLARE 
   NOTE NUMBER :=16;
BEGIN
   IF NOTE >= 16  THEN 
   dbms_output.PUT_LINE( 'Tres bien');
   ELSIF NOTE >= 14  THEN 
   dbms_output.PUT_LINE( 'Bien');
   ELSIF NOTE >= 10  THEN 
   dbms_output.PUT_LINE( 'Passable');
   ELSE
   dbms_output.PUT_LINE( 'Insuffisant');
   END IF;
END;
/
------------------------------------------
DECLARE
   x integer :=0;
BEGIN
   LOOP
      x:= x+1;
      dbms_output.PUT_LINE(x);
      exit when x=5;
    END LOOP;
END;
/
------------------------------------------
DECLARE
   x integer :=0;
   y integer :=0;
BEGIN
  LOOP
    x := x+1;
    y :=0;
    <<label1>>
    LOOP
       y:=y+1;
       exit label1 when y>9;
       DBMS_OUTPUT.put_line(x ||'*'||y||'='||x*y);
    end loop label1;
  exit when x=5;
  end loop;
END;
/
