DESC COURS;
DESC INSCRIPTION;
DESC Etudiant;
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

--a) Afficher tous les étudiants
select * from etudiant;
--b) Afficher le nom et prénom des étudiants du département Informatique
select e.nom, e.prenom from Etudiant e
Join Departement d on e.id_dept =d.id_dept
where d.nom_dept = 'Informatique';
--c) Afficher les étudiants ayant obtenu une note supérieure à 15
select * from Etudiant E
join inscription I on E.id_etudiant = I.id_etudiant
where note>15;

-----------Fonctions d’agrégation
---a) Moyenne des notes par  cours
SELECT c.nom_cours,AVG(i.note) AS moyenne
FROM Cours c
Join inscription i on c.id_cours=i.id_cours
GROUP BY c.nom_cours;
 
---b) Nombre d’étudiants par département
select d.nom_dept, COUNT(*) from departement d
join etudiant e on e.id_dept=d.id_dept
group by d.nom_dept;
----
SELECT d.nom_dept, COUNT(e.id_etudiant) AS nb_etudiants
FROM Departement d
LEFT JOIN Etudiant e ON d.id_dept = e.id_dept
GROUP BY d.nom_dept;

----Sous-requêtes
----a) Étudiants ayant une note supérieure à la moyenne générale
select e.* from etudiant e 
inner join inscription i  on e.id_etudiant= i.id_etudiant
where i.note > (select AVG(note)as moyenne_general from inscription)
--7. Vues
---Créer une vue affichant les moyennes de chaque 
Create view vue_moyenne AS
select e.id_etudiant, e.nom, e.prenom, AVG(i.note) AS moyenne
from Etudiant e
Left join inscription i on e.id_etudiant=i.id_etudiant
Group by e.id_etudiant, e.nom , e.prenom;

select * from vue_moyenne
----Mise à jour et suppression
---a) Modifier la note de l’étudiant Ali Amine pour le cours 10
update inscription
set note = 10
where id_cours =10 AND id_etudiant in (select id_etudiant from etudiant where prenom= 'Amine' AND nom='Ali');

select * from inscription;
select * from etudiant;
----b) Supprimer les étudiants du département Mathématiques
delete from etudiant
where id_dept in (select id_dept from departement where nom_dept='Mathématiques');
=> pa de suppresion ==== violation de contrainte
---9. Gestion des privilèges (optionnel – si tu utilises Oracle ou PostgreSQL)
create user enseignant IDENTIFIED BY '123';



------Typage en pl sql 
-- subtype : permet de definir un sous type a partir d'un type existant , avec eventuellement des contraintes
--%TYPE : permet de declarer une variable ayant le type d'une colonne ou d'une autre variable 
--%RowTYPE : permet de declarer un enregistrement contenant les champs correspondant a une ligne comlete d'une table ou d'un curseur 

--1. subtype
subtype nom_sous_type is type_existant;
 set Serveroutput on ; 
Declare
  Subtype type_note is Number(4,2);
     v_note type_note := 15.50;
---  v_note number(4,4) := 15.50;
BEGIN
   DBMS_OUTPUT.PUT_LINE('NOTE : '|| v_note);
END;
/
-------
declare
  SUBTYPE type_note is pls_integer
   RANGE 0..20;
     v_note type_note := 19;
---  v_note number(4,4) := 15.50;
BEGIN
   DBMS_OUTPUT.PUT_LINE(v_note);
END;
/
---
DECLARE 
  SUBTYPE type_note IS NUMBER;
  v_note type_note :=18;
Begin
  if v_note BETWEEN 0 AND 20 THEN
    DBMS_OUTPUT.PUT_LINE('NOTE VALIDE');
  ELSE
    DBMS_OUTPUT.PUT_LINE('NOTE INVALIDE');
   END IF;
END;
/
----------------------------%tYPE-----------------
nom_variable table.colonne%TYPE;

create table etudiant(
id_etudiant number(6);
nom varchar(50);
prenom varchar(50);
date_naissance DAte 
);

DESC etudiant;
----------
DECLARE
       v_nom etudiant.nom%TYPE;
begin
    select nom into v_nom from etudiant where id_etudiant =1001;
    DBMS_output.put_line('nom : ' || v_nom);
END;
/
---------
DECLARE
    v_id          Etudiant.id_etudiant%TYPE;
    v_nom         Etudiant.nom%TYPE;
    v_prenom      Etudiant.prenom%TYPE;
    v_date_naiss  Etudiant.DATE_NAISSANCE%TYPE;
BEGIN
    SELECT id_etudiant, nom, prenom, DATE_NAISSANCE
    INTO v_id, v_nom, v_prenom, v_date_naiss
    FROM Etudiant
    WHERE id_etudiant = 1001;

    DBMS_OUTPUT.PUT_LINE(
        v_id || ' - ' || v_nom || ' ' || v_prenom
    );
END;
/


--------%ROWTYPE
nom_varaible table%ROWTYPE;


DECLARE
    v_etudiant etudiant%ROWTYPE; --v_etudiant : est un enregistrement contenant les champs de la table ETudiant 
BEGIN 
  select * into v_etudiant from etudiant where id_etudiant =1001;
  
  DBMS_OUTPUT.PUT_line('id : ' || v_etudiant.id_etudiant);
  DBMS_OUTPUT.PUT_line('nom : ' || v_etudiant.nom);
  DBMS_OUTPUT.PUT_line('PRenom : ' || v_etudiant.prenom);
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
-----------------------Type is record-------------------------
Declare 
  TYPE type_etudiant IS RECORD(
     id number,
     nom varchar2(50),
     prenom varchar2(50),
     moyenne number(4,2)
     );
     
   v_etudiant type_etudiant;
BEGIN
   v_etudiant.id      :=1001;
   v_etudiant.nom     := 'ALAMI';
   v_etudiant.prenom  := 'ALI';
   v_etudiant.moyenne :=15.75;
   
   DBMS_output.PUT_LINE('ID : ' ||v_etudiant.id );
   DBMS_output.PUT_LINE('NOM : ' ||v_etudiant.nom );
   DBMS_output.PUT_LINE('PRENOM : ' ||v_etudiant.prenom );
   DBMS_output.PUT_LINE('moyenne : ' ||v_etudiant.moyenne );
END;
/
-----------------------------
PROMPT 'CREATION D UN NOUVEAU EMPLOYE'
PROMPT 'ENTREZ LES DONNES DE NOUVEAU EMPLOYE:'

---DEMANDE DES INFORMATIONS:
ACCEPT V_NUMERO prompt ' Merci de saisir le NUMERO :'
ACCEPT V_NOM prompt 'NOM :'
ACCEPT V_SALAIRE prompt 'SALAIRE :'
ACCEPT V_DATE prompt 'DATE (MM/DD/YYYY) :'

----DECLARATION ET INITIALISATION DES VARIABLES
DECLARE
   V_NUMERO NUMBER(4) :=&V_NUMERO;
   V_NOM VARCHAR2(20) :='&V_NOM';
   V_SALAIRE NUMBER(10,2) :=&V_SALAIRE;
   V_DATE DATE :=to_DATE('&V_DATE','MM/DD/YYYY');
BEGIN
    DBMS_output.PUT_LINE('NUMERO : ' ||V_NUMERO );
    DBMS_output.PUT_LINE('NOM: ' ||V_NOM );
    DBMS_output.PUT_LINE('SALAIRE : ' ||V_SALAIRE );
    DBMS_output.PUT_LINE('DATE : ' ||V_DATE );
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
 DECLARE nom_emp varchar(20);
 BEGIN
    select nom into nom_emp from E_client where NO=201;
    dbms_output.put_line('le nom du client no 201 est ' ||nom_emp);
 END;
 /
 ---------------exemple 2-------
 set serveroutput on;
 DECLARE nom_emp E_client.nom%TYPE;
 BEGIN
    select nom into nom_emp from E_client where NO=201;
    dbms_output.put_line('le nom du client no 201 est ' ||nom_emp);
 END;
 /
 --------------------------------------
  set serveroutput on;
 DECLARE 
      nom_emp varchar(20);
      prenom_emp varchar(20);
 BEGIN
    select nom,prenom into nom_emp,prenom_emp from E_client where NO=201;
    dbms_output.put_line('le nom du client no 201 est ' ||nom_emp);
    dbms_output.put_line('le prenom du client no 201 est ' ||prenom_emp);
 END;
 /
-----------------------Record---------
Declare
        Type T_emp is RECORD(
        nom_emp varchar(20),
        prenom_emp varchar(20)
        );
       EMP T_emp;
 BEGIN
    select nom,prenom into EMP from E_client where NO=201;
    dbms_output.put_line('le nom du client no 201 est ' ||EMP.nom_emp);
    dbms_output.put_line('le prenom du client no 201 est ' ||EMP.prenom_emp);
 END;
 /
-------------------------%ROYTYPE
select * from e_client;
DECLARE
     EMP E_client%ROWTYPE;
BEGIN
   select * into EMP from E_client where NO=201;
   dbms_output.put_line('le nom du client no 201 est ' ||EMP.nom);
   dbms_output.put_line('le prenom du client no 201 est ' ||EMP.prenom);
   dbms_output.put_line('le telephone du client no 201 est ' ||EMP.telephone);
   dbms_output.put_line('adresse du client no 201 est ' ||EMP.adresse);
   dbms_output.put_line('ville du client no 201 est ' ||EMP.ville);
END;
/
---------
select * from E_client;
 set serveroutput on;
 DECLARE nom_emp varchar(20);
 BEGIN
    select nom into nom_emp from E_client where NO=901;
    dbms_output.put_line('le nom du client no 901 est ' ||nom_emp);
 END;
 /
---- ====> gestion d'exception
----------------------
 DECLARE nom_emp varchar(20);
 BEGIN
    select nom into nom_emp from E_client where NO=201 or NO=202;
    dbms_output.put_line('le nom du client no  est ' ||nom_emp);
 END;
 /
 ----===>  gestion de curseur pour ce probleme
 
-----------------------------------------------TP
---Exercice 1 — Récupérer une seule information
--Objectif : utiliser une variable simple avec SELECT ... INTO.
--Écrire un bloc PL/SQL qui :
--1. Déclare une variable V_NOM de type VARCHAR2(30).
--2. Récupère le nom du client dont le numéro est 201.
--3. Affiche le message : Le nom du client est : Idrissi.
DECLARE 
    v_nom VARCHAR2(30);
BEGIN
  select nom into v_nom from e_client where no=201;
  dbms_output.put_line('Le nom du client est :'||v_nom);
END;
/

--Exercice 2 — Récupérer plusieurs colonnes
--Objectif : utiliser plusieurs variables dans une même instruction SELECT INTO
--Écrire un bloc PL/SQL qui :
--1. Déclare deux variables V_NOM et V_PRENOM.
--2. Récupère le nom et le prénom du client numéro 202.
--3. Affiche son nom et son prénom dans deux lignes différentes.
--Travail supplémentaire : modifier le bloc pour récupérer également la ville du client et afficher les trois informations.
DECLARE
    V_NOM E_CLIENT.nom%TYPE;
    V_PRENOM E_CLIENT.prenom%TYPE;
    V_ville E_CLient.ville%TYPE;
BEGIN
    SELECT nom, prenom,ville
    INTO V_NOM, V_PRENOM, V_ville
    FROM E_CLIENT
    WHERE NO = 202;
 
    DBMS_OUTPUT.PUT_LINE('NOM: ' || V_NOM);
    DBMS_OUTPUT.PUT_LINE('PRENOM: ' || V_PRENOM);
    DBMS_OUTPUT.PUT_LINE('ville: ' || V_ville);
END;
/
----------
--Exercice 3 — Utiliser un type RECORD
--Créer un type T_EMPLOYE à l’aide de TYPE ... IS RECORD, contenant les champs suivants :
---------- NOM_EMP
---------- PRENOM_EMP
---------- SALAIRE_EMP
--Déclarer une variable V_EMP de ce type.
--Écrire ensuite un bloc PL/SQL qui récupère 
--les trois informations de l’employé numéro 403 directement dans les champs de V_EMP, puis les affiche.

select * from E_employe;
declare 
    tYPE T_EMPOYE is RECORD (
     nom_emp E_EMPLOYE.nom%type ,
prenom_emp E_EMPLOYE.prenom%type ,
salaire_emp E_EMPLOYE.salaire%type 
);
v_EMP T_EMPOYE ;
begin
select nom , prenom ,salaire into v_EMP.nom_emp ,v_EMP.prenom_emp , v_EMP.salaire_emp from E_EMPLOYE where no = 403 ;
 
DBMS_output.put_line('le nom de l employee est :'|| v_EMP.nom_emp );
DBMS_output.put_line('le prenom de l employe est : ' || v_EMP.prenom_emp );
DBMS_output.put_line('le salaire de l employe est : ' || v_EMP.salaire_emp );
end ;
/
------Exercice 4 — Récupérer une ligne complète avec %ROWTYPE
Écrire un bloc PL/SQL qui :
1. Déclare une variable V_EMP avec E_EMPLOYE%ROWTYPE.
2. Récupère la ligne complète de l’employé numéro 401.
3. Affiche son numéro, son nom, son prénom et son salaire.
Question : quelle différence existe-t-il entre un RECORD défini manuellement et une variable déclarée avec %ROWTYPE ?
set serveroutput on;
desc E_EMPLOYE;
declare
V_EMP E_EMPLOYE%ROWTYPE ;
begin
select *  into V_EMP from E_EMPLOYE where no = 401 ;
 
DBMS_OUTPUT.PUT_LINE('--- Données Record client ---');
    DBMS_OUTPUT.PUT_LINE('nom : ' || V_EMP.nom);
    DBMS_OUTPUT.PUT_LINE('prenom    : ' || V_EMP.prenom);
    DBMS_OUTPUT.PUT_LINE('salaire : ' || V_EMP.salaire);
    end;
    /   
 --------------------------------------------------------------------------------------
Exercice 5 — Application à la table des commandes
Notion : réutiliser la même technique sur une autre table.
On considère la table E_COMMANDE, avec les colonnes NO_COMMANDE, DATE_COMMANDE, NO_CLIENT et MONTANT.
Écrire un bloc PL/SQL qui :
1. Déclare une variable de type E_COMMANDE%ROWTYPE.
2. Récupère la commande numéro 100.
3. Affiche son numéro, sa date, le numéro du client associé et son montant.
Question complémentaire : pourquoi %ROWTYPE est-il pratique pour récupérer toutes les colonnes d’une commande ?

select * from E_COMMANDE;
SET SERVEROUTPUT ON;
Declare  
v_commande E_COMMANDE%ROWTYPE;
begin
select * 
into v_commande from E_commande where NO=601;
dbms_output.put_line('Numéro de commande : '||v_commande.No);
dbms_output.put_line('Date de commande  : '||v_commande.DATE_COMMANDE);
dbms_output.put_line('Date de client  : '||v_commande.CLIENT_NO);
dbms_output.put_line('Dmontant total  : '||v_commande.TOTAL);
 end;
/
----SOL2
SET SERVEROUTPUT ON;
DECLARE
    -- 1. Déclaration d'une variable de type E_COMMANDE%ROWTYPE
    V_CMD E_COMMANDE%ROWTYPE;
BEGIN
    -- 2. Récupération de la commande numéro 601 (ou 100 selon votre base)
    SELECT * INTO V_CMD
    FROM E_COMMANDE
    WHERE NO = 601; -- Remplacez 601 par 100 si la commande porte le numéro 100 f la base
 
    -- 3. Affichage du numéro, de la date, du numéro client et du montant (TOTAL)
    DBMS_OUTPUT.PUT_LINE('Numéro de commande : ' || V_CMD.NO);
    DBMS_OUTPUT.PUT_LINE('Date de commande   : ' || V_CMD.DATE_COMMANDE);
    DBMS_OUTPUT.PUT_LINE('Numéro du client   : ' || V_CMD.CLIENT_NO);
    DBMS_OUTPUT.PUT_LINE('Montant total      : ' || V_CMD.TOTAL);
END;
/
-------------------------------------
Exercice 6 — Comprendre les erreurs de SELECT INTO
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
 
-----------------------------------------questions
-----------------------------------------------------------------------------------


----------------------------------les stuctures de controles--------------------------
Declare
  x integer :=100;
  y integer :=15;
begin
    if x < y then 
       DBMS_OUTPUT.PUT_LINE('x est inferieur de y');
    else
         DBMS_OUTPUT.PUT_LINE('x est superieur de y');
    END IF;
END;
/
-----------exemple avec note etudiant 
Declare
  note number :=2;
BEGIN
    if note >= 10 then 
     DBMS_OUTPUT.PUT_LINE('etudiant admis');
    else
     DBMS_OUTPUT.PUT_LINE('etudiant non admis');
    END IF;
END;
/
---------
DECLARE 
   note number :=16;
BEGIN
    IF note >=16 then
       DBMS_OUTPUT.PUT_LINE('tres bien');
    ELSIF  note >=14 then
       DBMS_OUTPUT.PUT_LINE('bien');
    ELSIF  note >=10 then
       DBMS_OUTPUT.PUT_LINE('Passable');
    else
       DBMS_OUTPUT.PUT_LINE('insuffisant');
    END IF;
END;
/

------------------------
DECLARE
   x integer := -1;
BEGIN
   LOOP 
      x := x+1;
      DBMS_OUTPUT.PUT_LINE(x);
      --EXIT WHEN x=5;
    END LOOP;
END;
/
------------------------
set serveroutput on;
DECLARE
     x integer := 0;
     y integer := 0;
BEGIN
    LOOP 
       x:= X+1; ---x =1
       y:=0;
      <<label1>>
       loop
          y:=y+1;
          exit label1 when y>9;
          DBMS_output.put_line(x ||'*'||y||'='||x*y);
        END loop label1;
    exit when x=2;
    end loop;
END;
/

----------------------------------
DECLARE
  cpt integer :=0;
BEGIN
  while cpt < 5 LOOP
   DBMS_OUTPUT.PUT_LINE('valeur de cpt :' ||cpt);
   cpt :=cpt +1;
   END LOOP;
END;
/
-------------------------for---in----loop
FOR compteur in borne.in ...borne.sup loop
  instructions;
END loop
----------
begin
   for i in  1..5 loop
   DBMS_OUTPUT.PUT_LINE(i);
   exit when i>3;
   end loop;
END;
/
-----------------conclusion
Pour conclure, retenez les points suivants :
- IF...THEN exécute des instructions lorsque la condition est vraie.
- IF...THEN...ELSE prévoit un traitement pour chacun des deux cas.
- IF...ELSIF...ELSE permet de gérer plusieurs conditions.
- CASE facilite la sélection d’un traitement parmi plusieurs possibilités.
- LOOP répète les instructions jusqu’à une sortie explicite.
- WHILE répète les instructions tant qu’une condition est vraie.
- FOR répète les instructions sur une plage de valeurs.

Il faut également distinguer les instructions de décision des instructions de répétition :
les premières choisissent un chemin d’exécution, tandis que les secondes permettent d’exécuter plusieurs fois un traitement.

Enfin, un programme correct ne dépend pas uniquement de la syntaxe. 
Il faut aussi choisir la structure adaptée, définir des conditions cohérentes et vérifier que les boucles
se terminent correctement.

--------un bloc PL/SQL qui affiche les nombres de 1 à 10 avec une boucle FOR,
---puis qui indique pour chaque nombre s’il est pair ou impair.
BEGIN
  for i in 1..10 loop
    if MOD(i,2) = 0 then 
       DBMS_OUTPUT.PUT_LINE(i || 'est pair');
    else
      DBMS_OUTPUT.PUT_LINE(i || 'est impair');
    END IF;
  END LOOP;
END;
/
--------Exercices de niveau intermédiaire
----Exercice 1 — Classification d’une note
---Écrire un bloc PL/SQL qui déclare une variable NOTE initialisée à 14,5 
--et affiche une appréciation selon les règles suivantes :
- Note inférieure à 10 : Ajourné
- Note comprise entre 10 inclus et 12 exclus : Passable
- Note comprise entre 12 inclus et 14 exclus : Assez bien
- Note comprise entre 14 inclus et 16 exclus : Bien
- Note supérieure ou égale à 16 : Très bien

declare
note int := 18.5 ;
begin
case 
when note < 10 then
    dbms_output.put_line('ajourne ');
    when note < 12 and note >=10 then
        dbms_output.put_line('passable ');
    when note < 14  and note >= 12 then
        dbms_output.put_line('assez bien');
    when note < 16 and note >= 14 then
        dbms_output.put_line('bien');
    when note >= 16 then
        dbms_output.put_line('tres bien');
    else
        dbms_output.put_line('note invalide :)');
    end case;
end;
/
-----sol 2
 DECLARE
    note NUMBER := 14.5;
BEGIN
    CASE
        WHEN note >= 16 THEN
            DBMS_OUTPUT.PUT_LINE('Tres bien');
        WHEN note BETWEEN 14 AND 15 THEN
            DBMS_OUTPUT.PUT_LINE('Bien');
        WHEN note BETWEEN 12 AND 13 THEN
            DBMS_OUTPUT.PUT_LINE('Assez bien');
        WHEN note BETWEEN 10 AND 11 THEN
            DBMS_OUTPUT.PUT_LINE('Passable');
        WHEN note < 10 THEN
            DBMS_OUTPUT.PUT_LINE('Ajourne');
    END CASE;
END;
/
---
DECLARE
    NOTE NUMBER := 14.5;
BEGIN
    IF NOTE < 10 THEN
        DBMS_OUTPUT.PUT_LINE('Ajourne');
    ELSIF NOTE < 12 THEN
        DBMS_OUTPUT.PUT_LINE('Passable');
    ELSIF NOTE < 14 THEN
        DBMS_OUTPUT.PUT_LINE('Assez bien');
    ELSIF NOTE < 16 THEN
        DBMS_OUTPUT.PUT_LINE('Bien');
    ELSE
        DBMS_OUTPUT.PUT_LINE('Tres bien');
    END IF;
END;
/      

------------------------------------ex2
Exercice 2 — Calcul d’une remise commerciale
Une entreprise accorde une remise selon le montant d’un achat :
Montant de l’achat	Remise
Inférieur à 1 000 DH	0 %
De 1 000 à moins de 5 000 DH	5 %
De 5 000 à moins de 10 000 DH	10 %
10 000 DH ou plus	15 %

Écrire un bloc PL/SQL qui :
1. Déclare une variable MONTANT initialisée à 7 500.
2. Détermine le taux de remise.
3. Calcule le montant de la remise.
4. Affiche le montant initial, le taux appliqué et le montant final à payer.

Remise = (Montant * taux)/100            net a payer = Montant -remise
---
SET SERVEROUTPUT ON;
 
DECLARE
    v_montant NUMBER := 7500;
    v_net     NUMBER;
    v_remise  NUMBER;
BEGIN
    IF v_montant < 1000 THEN 
        v_remise := 0;
    ELSIF v_montant >= 1000 AND v_montant < 5000 THEN
        v_remise := 0.05; 
    ELSIF v_montant >= 5000 AND v_montant < 10000 THEN
        v_remise := 0.10; 
    ELSE
        v_remise := 0.15; 
    END IF;
    v_net := v_montant - (v_montant * v_remise);
    DBMS_OUTPUT.PUT_LINE('Montant initial: ' || v_montant);
    DBMS_OUTPUT.PUT_LINE('Remise: ' || (v_remise * 100) || '%');
    DBMS_OUTPUT.PUT_LINE('Montant net: ' || v_net);
END;
/
---------------------
declare
montant number(6,2):=7500;
montant_final number(6,2) := 0;
begin
case
    when montant < 1000 then
     montant_final := montant - montant * 0;
        dbms_output.put_line('pas de remise ; '|| montant || 'taux applique : '|| '0%' || 'montant final : ' || montant_final);
    when montant between 1000 and 5000 then
    montant_final := montant - montant * 0.050;
        dbms_output.put_line( montant || 'taux applique : '|| '5%' || 'montant final : '|| montant_final);
    when montant between 5000 and 10000 then
    montant_final := montant - montant*0.1 ;
        dbms_output.put_line( montant || 'taux applique : '|| '10%' || 'montant final : '|| montant_final);
    when montant >= 10000 then
    montant_final := montant - montant*0.15 ;
        dbms_output.put_line( montant || 'taux applique : '|| '15%' || 'montant final : '|| montant_final);
 
    else
        dbms_output.put_line('montant invalide');
    end case;
end;
------------
DECLARE
    v_montant NUMBER := 6000;
    v_taux    NUMBER;
    v_remise  NUMBER;
    v_net     NUMBER;
BEGIN
    IF v_montant < 1000 THEN
        v_taux := 0;

    ELSIF v_montant < 5000 THEN
        v_taux := 5;

    ELSIF v_montant < 10000 THEN
        v_taux := 10;

    ELSE
        v_taux := 15;
    END IF;

    v_remise := v_montant * v_taux / 100;
    v_net := v_montant - v_remise;

    DBMS_OUTPUT.PUT_LINE('Montant initial : ' || v_montant);
    DBMS_OUTPUT.PUT_LINE('Taux de remise : ' || v_taux || '%');
    DBMS_OUTPUT.PUT_LINE('Remise : ' || v_remise);
    DBMS_OUTPUT.PUT_LINE('Montant à payer : ' || v_net);
END;
/
----------ex3---
Exercice 3 — Menu de gestion avec CASE
Une application propose les opérations suivantes :
- Option 1 : afficher Ajouter un client
- Option 2 : afficher Modifier un client
- Option 3 : afficher Supprimer un client
- Option 4 : afficher Rechercher un client
- Toute autre option : afficher Option invalide
Écrire un bloc PL/SQL utilisant CASE avec une variable OPTION_MENU initialisée à 3.
--
DECLARE
    OPTION_MENU NUMBER := &OPTION_MENU;
BEGIN
    CASE OPTION_MENU
        WHEN 1 THEN
            DBMS_OUTPUT.PUT_LINE('Ajouter un client');
        WHEN 2 THEN
            DBMS_OUTPUT.PUT_LINE('Modifier un client');
        WHEN 3 THEN
            DBMS_OUTPUT.PUT_LINE('Supprimer un client');
        WHEN 4 THEN
            DBMS_OUTPUT.PUT_LINE('Rechercher un client');
        ELSE
            DBMS_OUTPUT.PUT_LINE('Option invalide, choose from 1 to 4.');
    END CASE;
END;
/
-------Partie 2 — Exercices sur les boucles
Exercice 5 — Compteur avec LOOP
Écrire un bloc PL/SQL qui affiche les nombres de 1 à 15 en utilisant obligatoirement LOOP...EXIT WHEN.
Le programme doit :
1. Initialiser un compteur à 0.
2. Incrémenter le compteur à chaque itération.
3. Afficher sa valeur.
4. Quitter la boucle lorsque le compteur atteint 15.
Questions de réflexion :
- Pourquoi faut-il incrémenter le compteur ?
- Que se passe-t-il si l’instruction EXIT WHEN est supprimée ?
- À quel endroit peut-on placer la condition de sortie ?
--
SET SERVEROUTPUT ON;
DECLARE
  compteur NUMBER := 0;
BEGIN
  LOOP
    compteur := compteur + 1;
    DBMS_OUTPUT.PUT_LINE(compteur);
    EXIT WHEN compteur = 15;
  END LOOP;
END;
/
----
--Partie 3 — Exercices combinant plusieurs structures
Exercice 9 — Nombres pairs, impairs et divisibles par 5
Écrire un bloc PL/SQL qui parcourt les entiers de 1 à 30.
Pour chaque entier :
-- S’il est divisible par 5, afficher Multiple de 5.
-- Sinon, s’il est pair, afficher Nombre pair.
-- Sinon, afficher Nombre impair.
--Utiliser une boucle FOR combinée avec IF...ELSIF...ELSE.
BEGIN
    FOR i IN 1..30 LOOP
        IF MOD(i, 5) = 0 THEN
            DBMS_OUTPUT.PUT_LINE(i || ' : Multiple de 5');
        ELSIF MOD(i, 2) = 0 THEN
            DBMS_OUTPUT.PUT_LINE(i || ' : Nombre pair');
        ELSE
            DBMS_OUTPUT.PUT_LINE(i || ' : Nombre impair');
        END IF;
    END LOOP;
END;
/
----
begin
 for i in 1..30 loop
   if MOD(i,5) = 0 then
     if MOD(i,2) = 0 then
     dbms_output.put_line(i ||' est multiplie a 5 et il est pair');
     else
    dbms_output.put_line(i ||' est multiplie a 5 et il est impair');
   end if ;
   ELSIF MOD(i,2) = 0 then
      dbms_output.put_line(i ||' est pair ');
   else
     dbms_output.put_line(i ||' est impair');
end if ;
end loop ;
end ;
-----
--Exercice 10 — Recherche d’un nombre
--Écrire un bloc PL/SQL qui recherche le nombre 37 dans une suite d’entiers générés de 1 à 50.
--Le programme doit :
--1. Parcourir les nombres à l’aide d’une boucle LOOP.
--2. Afficher chaque nombre examiné.
--3. Arrêter la recherche lorsque le compteur atteint 37.
--4. Afficher Nombre trouvé.
DECLARE
    v_count INT := 0; 
BEGIN
    LOOP
        v_count := v_count + 1;
        DBMS_OUTPUT.PUT_LINE(v_count);
        IF v_count = 37 THEN
            EXIT;
        END IF; 
        EXIT WHEN v_count = 50;
    END LOOP;
END;
/
----------------------------------
Exercice 11 — Gestion des salaires
Une entreprise applique les règles suivantes :
- Salaire inférieur à 4 000 DH : augmentation de 10 %.
- Salaire compris entre 4 000 DH inclus et 7 000 DH exclus : augmentation de 7 %.
- Salaire supérieur ou égal à 7 000 DH : augmentation de 5 %.
Écrire un bloc PL/SQL qui parcourt cinq salaires successifs : 3 500, 4 500, 6 500, 7 000 et 9 000 DH.

Pour chaque salaire, afficher :
- Le salaire initial.
- Le taux d’augmentation.
- Le montant de l’augmentation.
- Le nouveau salaire.
Utiliser une boucle FOR et une structure IF...ELSIF...ELSE.

SET SERVEROUTPUT ON;
DECLARE
  v_salaire_init   NUMBER;
  v_taux           NUMBER;
  v_montant_aug    NUMBER;
  v_nouveau_salaire NUMBER;
BEGIN
  FOR i IN 1..5 LOOP
    IF i = 1    THEN v_salaire_init := 3500;
    ELSIF i = 2 THEN v_salaire_init := 4500;
    ELSIF i = 3 THEN v_salaire_init := 6500;
    ELSIF i = 4 THEN v_salaire_init := 7000;
    ELSE  v_salaire_init := 9000;
    END IF;
    IF v_salaire_init < 4000 THEN v_taux := 10;
    ELSIF v_salaire_init >= 4000 AND v_salaire_init < 7000 THEN  v_taux := 7;
    ELSE v_taux := 5;
    END IF;
    v_montant_aug     := v_salaire_init * (v_taux / 100);
    v_nouveau_salaire := v_salaire_init + v_montant_aug;
    DBMS_OUTPUT.PUT_LINE('----------------------------------------');
    DBMS_OUTPUT.PUT_LINE('Salaire initial         : ' || v_salaire_init || ' DH');
    DBMS_OUTPUT.PUT_LINE('Taux d''augmentation    : ' || v_taux || ' %');
    DBMS_OUTPUT.PUT_LINE('Montant d''augmentation  : ' || v_montant_aug || ' DH');
    DBMS_OUTPUT.PUT_LINE('Nouveau salaire         : ' || v_nouveau_salaire || ' DH');
  END LOOP;
END;
/
-----SOL2
DECLARE
    v_salaire    NUMBER;
    v_taux       NUMBER;
    v_augmentation NUMBER;
    v_nouveau    NUMBER;
BEGIN
    FOR i IN 1..5 LOOP
        CASE i
            WHEN 1 THEN v_salaire := 3500;
            WHEN 2 THEN v_salaire := 4500;
            WHEN 3 THEN v_salaire := 6500;
            WHEN 4 THEN v_salaire := 7000;
            WHEN 5 THEN v_salaire := 9000;
        END CASE;

        IF v_salaire < 4000 THEN v_taux := 10;
        ELSIF v_salaire < 7000 THEN v_taux := 7;
        ELSE v_taux := 5;
        END IF;

        v_augmentation := v_salaire * v_taux / 100;
        v_nouveau := v_salaire + v_augmentation;

        DBMS_OUTPUT.PUT_LINE(
            'Ancien salaire : ' || v_salaire
            || ' | Taux : ' || v_taux || '%'
            || ' | Augmentation : ' || v_augmentation
            || ' | Nouveau salaire : ' || v_nouveau
        );
    END LOOP;
END;
/
---------Exercice 12
--Exercice 12 — Traitement d’une table de clients
--On considère la table E_CLIENT du cours, qui contient notamment les colonnes NO, NOM et VILLE. 
--Écrire un bloc PL/SQL qui :
--1. Parcourt les numéros de clients de 1 à 10.
--2. Recherche le nom et la ville de chaque client avec SELECT...INTO.
--3. Affiche les informations du client si celui-ci existe.
--4. Affiche un message adapté si aucun client ne correspond au numéro recherché.
Indication : cet exercice nécessite une structure répétitive et la gestion de l’exception NO_DATA_FOUND. 
Pour éviter qu’un client absent interrompe tout le programme,
vous pouvez placer la recherche dans un bloc PL/SQL imbriqué comportant sa propre section EXCEPTION.
select * from e_client;
SET SERVEROUTPUT ON;  
DECLARE 
    v_nom   E_CLIENT.NOM%TYPE; 
    v_ville E_CLIENT.VILLE%TYPE; 
BEGIN 
    FOR i IN 1..10 LOOP ----    FOR i IN 201..203 LOOP 
        BEGIN 
            SELECT NOM, VILLE 
            INTO v_nom, v_ville 
            FROM E_CLIENT 
            WHERE NO = i; 
            DBMS_OUTPUT.PUT_LINE('Nom : ' || v_nom || ' - Ville : ' || v_ville); 
        EXCEPTION 
            WHEN NO_DATA_FOUND THEN 
                DBMS_OUTPUT.PUT_LINE('Client ' || i || ' introuvable'); 
        END; 
    END LOOP; 
END; 
/ 
----Partie 4 — Exercices avancés pour évaluer la maîtrise
--Exercice 13 — Contrôle de saisie d’une note
--Écrire un bloc PL/SQL qui traite une note comprise entre 0 et 20.
--Le programme doit :
-- Afficher Note invalide si la note est inférieure à 0 ou supérieure à 20.
-- Sinon, afficher l’appréciation correspondante : Insuffisant, Passable, Bien ou Très bien.
-- Réaliser le contrôle avec IF, puis refaire la classification avec CASE lorsque cela est adapté.
--Objectif : vérifier que l’étudiant distingue la validation d’une donnée de sa classification.
SET SERVEROUTPUT ON;
DECLARE
    v_note NUMBER := 14.5;
BEGIN
    IF v_note < 0 OR v_note > 20 THEN
        DBMS_OUTPUT.PUT_LINE('Note invalide');
    ELSIF v_note < 10 THEN
        DBMS_OUTPUT.PUT_LINE('Insuffisant');
    ELSIF v_note < 12 THEN
        DBMS_OUTPUT.PUT_LINE('Passable');
    ELSIF v_note < 16 THEN
        DBMS_OUTPUT.PUT_LINE('Bien');
    ELSE
        DBMS_OUTPUT.PUT_LINE('Très bien');
    END IF;
END;
/
----sol case 
declare 
note number  := &note ;
begin
if note < 0 or note > 20 then
    dbms_output.put_line('la note est invalid') ;
else 
case  
        when note < 10 then 
         dbms_output.put_line('Insuffisant');
        when note >= 10 and note < 12 then 
        dbms_output.put_line('Passable');
        when note >= 12 and note < 16 then 
        dbms_output.put_line('Bien');
        when note >= 16 and note <= 20 then 
        dbms_output.put_line('Tres Bien');
        else 
        dbms_output.put_line('la note est invalid');
        end case ;
end if ;
end ;
/

------------------------------------------------------------------------------------
--Exercice 14 — Somme jusqu’à dépassement d’un seuil
--Écrire un bloc PL/SQL qui additionne successivement les entiers positifs à partir de 1 jusqu’à ce que la somme dépasse 100.
--Le programme doit afficher :
-- Chaque entier ajouté.
-- La somme après chaque addition.
-- Le nombre total d’itérations.
-- La somme finale.
--Utiliser LOOP...EXIT WHEN.
--Question de réflexion : pourquoi ne peut-on pas connaître directement le nombre d’itérations sans effectuer le calcul ?
DECLARE
    v_sum INT := 0;
    v_count INT := 0;
    v_number INT := 1;
BEGIN
    LOOP
        DBMS_OUTPUT.PUT_LINE('---------------------------');
        DBMS_OUTPUT.PUT_LINE('Entier ajouté : ' || v_number);
        v_sum := v_sum + v_number;
        v_count := v_count + 1;
        DBMS_OUTPUT.PUT_LINE('Somme après addition : ' || v_sum);
        DBMS_OUTPUT.PUT_LINE('Nombre total d''itérations : ' || v_count); 
        DBMS_OUTPUT.PUT_LINE('---------------------------'); 
        v_number := v_number + 1;
        EXIT WHEN v_sum > 100;
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('===============');
    DBMS_OUTPUT.PUT_LINE('Somme finale : ' || v_sum);
    DBMS_OUTPUT.PUT_LINE('Total des itérations : ' || v_count);
    DBMS_OUTPUT.PUT_LINE('===============');
END;
/
-----SOL2
DECLARE
    v_i         NUMBER := 1;
    v_somme     NUMBER := 0;
    v_compteur  NUMBER := 0;
BEGIN
    LOOP
        v_somme := v_somme + v_i;
        v_compteur := v_compteur + 1;
        DBMS_OUTPUT.PUT_LINE('Nombre = ' || v_i|| ' | Somme cumulée = ' || v_somme);
        EXIT WHEN v_somme > 100;
        v_i := v_i + 1;
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('Somme finale = ' || v_somme);
    DBMS_OUTPUT.PUT_LINE('Nombre d''itérations = ' || v_compteur);
END;
/
---------------------------------------------
--Exercice 15 — Analyse d’un programme erroné
--Le programme suivant contient plusieurs problèmes :
DECLARE
    i INTEGER := 1;
BEGIN
    WHILE i <= 5 LOOP
        IF MOD(i, 2) = 0 THEN
            DBMS_OUTPUT.PUT_LINE(i || ' est pair');
        ELSE
            DBMS_OUTPUT.PUT_LINE(i || ' est impair');
        END IF;
    END LOOP;
END;
/
--Questions :
--1. Pourquoi ce programme ne termine-t-il pas normalement ? la boucle est infini 
--2. Quelle instruction manque-t-il ? une boucle conditionnelle doit comporter un mécanisme permettant 
--de faire évoluer l’état du programme vers la fin de la boucle. Ici, c’est l’incrémentation i := i + 1.
--3. Où faut-il la placer ?
--4. Réécrire le programme corrigé.
--5. Quel serait le résultat si la condition devenait i < 5 ?
DECLARE
    i INTEGER := 1;
BEGIN
    WHILE i <= 5 LOOP
        IF MOD(i, 2) = 0 THEN
            DBMS_OUTPUT.PUT_LINE(i || ' est pair');
        ELSE
            DBMS_OUTPUT.PUT_LINE(i || ' est impair');
        END IF;
 
        i := i + 1;
    END LOOP;
END;
/
-------------------------
Exercice 16 — Mini-projet : gestion des résultats des étudiants
Écrire un programme PL/SQL qui traite les notes de cinq étudiants : 8, 12, 17, 9 et 14.

Le programme doit :
1. Parcourir les cinq notes à l’aide d’une boucle.
2. Vérifier que chaque note appartient à l’intervalle de 0 à 20.
3. Classer chaque étudiant comme admis ou non admis, avec 10 comme seuil d’admission.
4. Afficher l’appréciation selon la note.
5. Calculer le nombre d’étudiants admis et non admis.
6. Afficher le taux de réussite à la fin.
Contraintes : combiner une boucle FOR, une structure IF...ELSIF...ELSE et des compteurs.
------solution 
DECLARE
    v_nb_admis     NUMBER := 0;
    v_nb_non_admis NUMBER := 0;
    v_total        NUMBER := 5;
    v_note         NUMBER;
    v_taux         NUMBER;
BEGIN
    FOR i IN 1..v_total LOOP
        v_note := 4 + (i * 2);
        IF v_note < 0 OR v_note > 20 THEN
            DBMS_OUTPUT.PUT_LINE('Étudiant ' || i || ' : Note invalide (' || v_note || ')');
        ELSIF v_note >= 10 THEN
            DBMS_OUTPUT.PUT_LINE('Étudiant ' || i || ' (Note : ' || v_note || ') -> Admis');
            v_nb_admis := v_nb_admis + 1;
        ELSE
            DBMS_OUTPUT.PUT_LINE('Étudiant ' || i || ' (Note : ' || v_note || ') -> Non admis');
            v_nb_non_admis := v_nb_non_admis + 1;
        END IF;
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('----------------------------------------');
    DBMS_OUTPUT.PUT_LINE('Nombre d''étudiants admis : ' || v_nb_admis);
    DBMS_OUTPUT.PUT_LINE('Nombre d''étudiants non admis : ' || v_nb_non_admis);  
    v_taux := (v_nb_admis / v_total) * 100;
    DBMS_OUTPUT.PUT_LINE('Taux de réussite : ' || v_taux || '%');
END;
/
-----solution2 
DECLARE
    TYPE t_notes IS VARRAY(5) OF NUMBER;

    v_notes t_notes := t_notes(8, 12, 17, 9, 14);

    v_admis       NUMBER := 0;
    v_non_admis   NUMBER := 0;
    v_total_valides NUMBER := 0;
    v_taux        NUMBER;
    v_note        NUMBER;
BEGIN
    FOR i IN 1..v_notes.COUNT LOOP
        v_note := v_notes(i);

        DBMS_OUTPUT.PUT_LINE('----------------------');
        DBMS_OUTPUT.PUT_LINE( 'Étudiant ' || i || ' : note = ' || v_note );
        IF v_note < 0 OR v_note > 20 THEN
            DBMS_OUTPUT.PUT_LINE('Note invalide');
        ELSE
            v_total_valides := v_total_valides + 1;
            IF v_note >= 10 THEN
                DBMS_OUTPUT.PUT_LINE('Résultat : Admis');
                v_admis := v_admis + 1;
            ELSE
                DBMS_OUTPUT.PUT_LINE('Résultat : Non admis');
                v_non_admis := v_non_admis + 1;
            END IF;
            CASE
                WHEN v_note < 10 THEN
                    DBMS_OUTPUT.PUT_LINE('Appréciation : Insuffisant');
                WHEN v_note < 12 THEN
                    DBMS_OUTPUT.PUT_LINE('Appréciation : Passable');
                WHEN v_note < 14 THEN
                    DBMS_OUTPUT.PUT_LINE('Appréciation : Assez bien');
                WHEN v_note < 16 THEN
                    DBMS_OUTPUT.PUT_LINE('Appréciation : Bien');
                ELSE
                    DBMS_OUTPUT.PUT_LINE('Appréciation : Très bien');
            END CASE;
        END IF;
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('======================');
    DBMS_OUTPUT.PUT_LINE('Nombre d''admis : ' || v_admis);
    DBMS_OUTPUT.PUT_LINE('Nombre de non-admis : ' || v_non_admis);

    IF v_total_valides > 0 THEN
        v_taux := v_admis * 100 / v_total_valides;
        DBMS_OUTPUT.PUT_LINE( 'Taux de réussite : ' || ROUND(v_taux, 2) || '%' );
    ELSE
        DBMS_OUTPUT.PUT_LINE('Aucune note valide à évaluer');
    END IF;
END;
/
--------------------------------------------------------------------------------------------------------------
----------------------------------------------------------
----------------------------------------------------Transactions-----------------------------------------------
select * from E_client;
INSERT INTO E_CLIENT VALUES (204, 'ilyass', 'ENNAJY', '0612345678', '12 rue Hassan II', 'Casablanca', 'Maroc', '20000', 'Client fidèle');
INSERT INTO E_CLIENT VALUES (205, 'KANNANI', 'SAAD', '0678123456', '45 Bd Mohammed V', 'Rabat', 'Maroc', '10000', NULL);
COMMIT;----confirme les modifications.


--
INSERT INTO E_CLIENT VALUES (206, 'ilyass', 'ENNAJY', '0612345678', '12 rue Hassan II', 'Casablanca', 'Maroc', '20000', 'Client fidèle');
INSERT INTO E_CLIENT VALUES (207, 'KANNANI', 'SAAD', '0678123456', '45 Bd Mohammed V', 'Rabat', 'Maroc', '10000', NULL);
ROLLBACK;---annule les modifications non validées.


----savepoint
INSERT INTO E_CLIENT VALUES (208, 'iriki', 'achraf', '0612345678', '12 rue Hassan II', 'Casablanca', 'Maroc', '20000', 'Client fidèle');
INSERT INTO E_CLIENT VALUES (209, 'elbahri', 'hind', '0678123456', '45 Bd Mohammed V', 'Rabat', 'Maroc', '10000', NULL);

savepoint point1;

INSERT INTO E_CLIENT VALUES (210, 'alaoui', 'ahmed', '0612345678', '12 rue Hassan II', 'Casablanca', 'Maroc', '20000', 'Client fidèle');
INSERT INTO E_CLIENT VALUES (211, 'benani', 'omar', '0678123456', '45 Bd Mohammed V', 'Rabat', 'Maroc', '10000', NULL);

Rollback to point1;
COMMIT;

--insert 208
--insert 209
--- savepoint point1 ====> point de controle --> ne ve valide pas les donnes --> il cree un point de retour possible
--insert 210
--insert 211
-- rollback to point1
--commit


--------Mise en OEUVRE 
--creation de table 
CREATE TABLE Trans(
      ID number(5) Primary key,
      nom varchar(20));
---> CREATE TABLE est une instruction ddl sous oracle 
--> les instructions DDL provoquent des validation implicites de transaction

--insertion des donnees
insert into Trans VALUES (1,'Ahmed');
insert into Trans VALUES (2,'sara');
insert into Trans VALUES (3,'youssef');

select * from Trans;

rollback;

select * from Trans;

insert into Trans VALUES (1,'Ahmed');
insert into Trans VALUES (2,'sara');
commit;

rollback;

----
insert into Trans VALUES (3,'youssef');
savepoint S1
insert into Trans VALUES (4,'Karima');
insert into Trans VALUES (5,'aya');
rollback to S1
select * from Trans;
commit;



-----
insert into Trans VALUES (4,'Karima');
Alter table Trans ADD (ville varchar2(30));
ROllback;



-----------------------------------------exemple en pl sql
Declare 
     v_id number := 10;
     v_nom Varchar2(20) := 'Salma';
BEGIN
     insert into Trans(id,nom)  VALUES (v_id,v_nom);
     COMMIT;
     DBMS_output.put_line('insertion validée avec succes ');
     Exception
        When others then ROLLBACK;
        DBMS_output.put_line('erreur'|| SQLERRM);

END;
/


---------read only
set TRANSACTION READ ONLY;

SELECT * FROM E_CLIENT;
SELECT nom, prenom from E_CLIENT where nom = 'salma';
COMMIT;

select * from trans;
--
--set TRANSACTION READ ONLY;
SET TRANSACTION READ WRITE;
update Trans
SET ville='casablanca'
where ID = 2;

---
SET TRANSACTION READ ONLY;
SELECT * FROM E_CLIENT;
DELETE FROM E_CLIENT
WHERE NO = 209;
COMMIT


--------------------------------------tp transactions
--Exercice 1 – Modification du salaire d'un employé
--Notions : UPDATE, COMMIT, ROLLBACK.
--Le responsable RH souhaite augmenter le salaire d'un employé.
--Écrire un bloc PL/SQL qui :
1. Demande de traiter l'employé ayant l'identifiant 401.
2. Augmente son salaire de 15 %.
3. Affiche l'ancien et le nouveau salaire.
4. Si le nouveau salaire est inférieur à 5 000, annule la modification avec ROLLBACK.
5. Sinon, valide la modification avec COMMIT.
6. Affiche un message indiquant si la transaction a été validée ou annulée.
'
---------------------------------------------------------------------------
--solution d'ilyass :
declare  v_id int := 401 ; new_salaire number ; old_salaire number ;
begin
select salaire into old_salaire from e_employe where no = v_id ; 
update E_EMPLOYE   set SALAIRE = SALAIRE + SALAIRE * 0.15 where no = v_id ; 
select salaire into new_salaire from e_employe where no = v_id ; 
dbms_output.put_line('salaire ancien : '|| old_salaire || ' || nouveaux salaire : '|| new_salaire );
if new_salaire < 5000 then rollback ; dbms_output.put_line('transaction est annulee');
else  commit ;
dbms_output.put_line('transaction est validee');
end if ;
end ;
/
select * from e_employe;
------ solution principal
SET SERVEROUTPUT ON;
DECLARE
    v_ancien_salaire E_EMPLOYE.SALAIRE%TYPE;
    v_nouveau_salaire E_EMPLOYE.SALAIRE%TYPE;
BEGIN
    -- Récupérer le salaire initial
    SELECT SALAIRE
    INTO v_ancien_salaire
    FROM E_EMPLOYE
    WHERE NO = 403;

    -- Augmenter le salaire de 15 %
    UPDATE E_EMPLOYE
    SET SALAIRE = SALAIRE * 1.15
    WHERE NO = 403;

    -- Récupérer le nouveau salaire
    SELECT SALAIRE
    INTO v_nouveau_salaire
    FROM E_EMPLOYE
    WHERE NO = 403;

    DBMS_OUTPUT.PUT_LINE('Ancien salaire : ' || v_ancien_salaire );
    DBMS_OUTPUT.PUT_LINE( 'Nouveau salaire : ' || v_nouveau_salaire);

    -- Vérification de la condition
    IF v_nouveau_salaire < 5000 THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE( 'Salaire insuffisant : modification annulee.');
    ELSE
        COMMIT;
        DBMS_OUTPUT.PUT_LINE('Modification validee avec succes.' );
    END IF;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('Employe introuvable.');

    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('Erreur : ' || SQLERRM);
END;
/
-----------------------------------
Exercice 3 – Utilisation de SAVEPOINT
Notions : SAVEPOINT, ROLLBACK TO SAVEPOINT, COMMIT.
Une entreprise souhaite réaliser trois opérations successives :
1. Modifier la ville du client numéro 201 en 'Rabat'. 
--SELECT * FROM e_CLIENT;
2. Créer un point de sauvegarde nommé SP_CLIENT.
3. Augmenter de 10 % le salaire de l'employé numéro 402.'
--SELECT * FROM e_Employe;
4. Créer un deuxième point de sauvegarde nommé SP_EMPLOYE.
5. Modifier le nom du service numéro 2.
SELECT * FROM e_service;
6. Annuler uniquement la troisième opération en revenant au point SP_EMPLOYE.
7. Valider les deux premières opérations avec COMMIT.
Travail demandé : Écrire un bloc PL/SQL qui réalise ces opérations et affiche un message après chaque étape.
-----solution de achraf:
SET SERVEROUTPUT ON; 
BEGIN
  UPDATE E_CLIENT SET VILLE = 'Rabat' WHERE NO = 201;
  DBMS_OUTPUT.PUT_LINE('1 : Ville du client modifiée avec succès.');
  SAVEPOINT SP_CLIENT;
  DBMS_OUTPUT.PUT_LINE('2 : Point de sauvegarde SP_CLIENT créé.');
  UPDATE E_EMPLOYE
  SET SALAIRE = SALAIRE * 1.10
  WHERE NO = 402;
  DBMS_OUTPUT.PUT_LINE('3 : Salaire de l''employé augmenté de 10%.');
  SAVEPOINT SP_EMPLOYE;
  DBMS_OUTPUT.PUT_LINE('4 : Point de sauvegarde SP_EMPLOYE créé.');
  UPDATE E_SERVICE
  SET NOM = 'Nouveau Service'
  WHERE NO = 2;
  DBMS_OUTPUT.PUT_LINE('5 : Nom du service modifié.'); 
  ROLLBACK TO SP_EMPLOYE;
  DBMS_OUTPUT.PUT_LINE('6 : Retour au point SP_EMPLOYE (modification du service annulée).');
  COMMIT;
  DBMS_OUTPUT.PUT_LINE('7 : Transaction validée (COMMIT effectué).');
END;
/

--Exercice 6 – Transfert d'un employé entre deux services
--Notions : transaction multi-table, SAVEPOINT, ROLLBACK.
--Un employé doit être transféré du service 1 vers le service 2.
--Écrire un bloc PL/SQL qui :
--1. Vérifie que l'employé existe.
--2. Vérifie que le service de destination existe.
--3. Crée un point de sauvegarde SP_TRANSFERT.
--4. Modifie le service de l'employé.
--5. Augmente son salaire de 8 %.
--6. Si une erreur survient pendant le transfert, revient au point de sauvegarde.
--7. Si toutes les opérations réussissent, valide la transaction.
--8. Affiche le résultat du transfert.
-----''''
select * from e_service
select * from E_EMPLOYE;

--sol saad 
SET SERVEROUTPUT ON;
DECLARE
    v_id NUMBER := 402;
    v_service NUMBER := 2;
    v_count NUMBER; 
BEGIN
    SELECT COUNT(*) INTO v_count FROM E_EMPLOYE WHERE NO = v_id;
    IF v_count = 0 THEN
        DBMS_OUTPUT.PUT_LINE('Employe introuvable.');
        RETURN;
    END IF;

    SELECT COUNT(*) INTO v_count FROM E_SERVICE WHERE NO = v_service;
 
    IF v_count = 0 THEN
        DBMS_OUTPUT.PUT_LINE('Service introuvable.');
        RETURN;
    END IF;

    SAVEPOINT SP_TRANSFERT;
    UPDATE E_EMPLOYE
    SET SERVICE_NO = v_service,
        SALAIRE = SALAIRE * 1.08
    WHERE NO = v_id;
 
    COMMIT;
 
    DBMS_OUTPUT.PUT_LINE('Transfert effectue avec succes.');
 
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO SP_TRANSFERT;
        DBMS_OUTPUT.PUT_LINE('Erreur : transfert annule.');
END;
/

------
SET SERVEROUTPUT ON;
DECLARE
    v_id_employe E_EMPLOYE.NO%TYPE := 401;
    v_id_service E_SERVICE.NO%TYPE := 2;
    v_salaire E_EMPLOYE.SALAIRE%TYPE;
    v_id_verif E_SERVICE.NO%TYPE ;
BEGIN
    -- Vérifier l'existence de l'employé
    SELECT SALAIRE
    INTO v_salaire
    FROM E_EMPLOYE
    WHERE NO = v_id_employe;

    -- Vérifier l'existence du service de destination
    SELECT NO
    INTO v_id_verif
    FROM E_SERVICE
    WHERE NO = v_id_service;

    SAVEPOINT SP_TRANSFERT;

    -- Transférer l'employé
    UPDATE E_EMPLOYE
    SET SERVICE_NO = v_id_service
    WHERE NO = v_id_employe;

    DBMS_OUTPUT.PUT_LINE('Employe transfere.');

    -- Augmenter son salaire de 8 %
    UPDATE E_EMPLOYE
    SET SALAIRE = SALAIRE * 1.08
    WHERE NO = v_id_employe;

    DBMS_OUTPUT.PUT_LINE('Salaire augmente de 8 %.');

    COMMIT;

    DBMS_OUTPUT.PUT_LINE( 'Transfert termine avec succes.'   );

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE(
            'Employe ou service inexistant. Transaction annulee.'
        );

    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE(
            'Erreur : ' || SQLERRM
        );
END;
/
--------------------------------SEQUENCE EN SQL 

CREATE SEQUENCE NOM_SEQ
INCREMENT BY PAS_INC
START WITH VAL_DEPART
MAXVALUE VAL_MAX;


------------------------
SET SERVEROUTPUT ON;
BEGIN
    DELETE FROM E_CLIENT WHERE NO = 9;
    IF SQL%ROWCOUNT = 0 THEN
        DBMS_OUTPUT.PUT_LINE( 'Aucun client ne correspond au numero 9.');
    ELSE
        DBMS_OUTPUT.PUT_LINE(
            SQL%ROWCOUNT || ' client(s) supprime(s).');
    END IF;
    COMMIT;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE(
            'Erreur lors de la suppression : ' || SQLERRM );
END;
/



SELECT NOM INTO NOM_emP FROM E_CLIENT ------> IMPOSSIBLE 

----------------------------------------cURSEUR -----------------------------------------
SET SERVEROUTPUT ON;
DECLARE
    CURSOR C_CLIENTS IS
        SELECT NO, NOM, VILLE
        FROM E_CLIENT;
    v_no E_CLIENT.NO%TYPE;
    v_nom E_CLIENT.NOM%TYPE;
    v_ville E_CLIENT.VILLE%TYPE;
BEGIN
    OPEN C_CLIENTS;
    LOOP
        FETCH C_CLIENTS
        INTO v_no, v_nom, v_ville;

        EXIT WHEN C_CLIENTS%NOTFOUND;

        DBMS_OUTPUT.PUT_LINE(
            'Numero : ' || v_no ||
            ' - Nom : ' || v_nom ||
            ' - Ville : ' || v_ville );
    END LOOP;
    CLOSE C_CLIENTS;
END;
/



-----
UPDATE E_EMPLOYE 
SET SALAIRE = SALAIRE * 1.10;



-----------------------
Cursor nom_curseur les parametres IS requetes_select;
---exemple
CURSOR client_rabat IS
Select no,nom
from E_clien
WHERE ville ='Rabat';
--------
if client_Rabat%ISOPEN then DBMS_OUTPUT.PUT_LINE('curseur ouvert'); end if;


-------
OPEN client_rabat;
FETCH client_rabat into NOCL, NOMCL;
 DBMS_OUTPUT.PUT_LINE('ligne de nombre recupere:' ||client_rabat%ROWCOUNT );
 CLOSE client_rabat;
-------------------------------------------------------------------------------------------------------------------------------------------
 DECLARE
    CURSOR CLIENT_RABAT IS
        SELECT NO, NOM  FROM E_CLIENT WHERE VILLE = 'Rabat';
    NOMCL E_CLIENT.NOM%TYPE;
    NOCL E_CLIENT.NO%TYPE;
BEGIN
    OPEN CLIENT_RABAT;
    DBMS_OUTPUT.PUT_LINE( 'Nbr lignes traitees : ' || CLIENT_RABAT%ROWCOUNT );
    FETCH CLIENT_RABAT INTO NOCL, NOMCL;
    WHILE CLIENT_RABAT%FOUND LOOP
        DBMS_OUTPUT.PUT_LINE('Client no : ' || NOCL ||' de nom : ' || NOMCL );
        DBMS_OUTPUT.PUT_LINE( 'Nbr lignes traitees : ' || CLIENT_RABAT%ROWCOUNT );
        FETCH CLIENT_RABAT INTO NOCL, NOMCL;
    END LOOP;
    CLOSE CLIENT_RABAT;
END;
/
--------------------
DECLARE
    CURSOR CLIENT_RABAT IS  SELECT NO, NOM FROM E_CLIENT WHERE VILLE = 'Rabat';
    CL_RB CLIENT_RABAT%ROWTYPE;
BEGIN
    OPEN CLIENT_RABAT;
    FETCH CLIENT_RABAT INTO CL_RB;
    WHILE CLIENT_RABAT%FOUND LOOP
         DBMS_OUTPUT.PUT_LINE(
            'Client no : ' || CL_RB.NO ||
            ' de nom : ' || CL_RB.NOM    );
        FETCH CLIENT_RABAT INTO CL_RB;
    END LOOP;
    CLOSE CLIENT_RABAT;
END;
/
------
DECLARE
    CURSOR CLIENT_RABAT IS
        SELECT NO, NOM
        FROM E_CLIENT
        WHERE VILLE = 'Rabat';
BEGIN
    FOR CL_RB IN CLIENT_RABAT LOOP
        DBMS_OUTPUT.PUT_LINE(
            'Client no : ' || CL_RB.NO ||
            ' de nom : ' || CL_RB.NOM );
    END LOOP;
END;
/
-----------
il existe deux façons de parcourir un curseur explicite :
-
La méthode manuelle avec OPEN, FETCH, WHILE et CLOSE.
La méthode simplifiée avec FOR ... IN curseur LOOP. 
SELECT * FROM E_CLIENT;
------
DECLARE
    CURSOR CLIENT_PAR_VILLE ( NOM_VILLE IN E_CLIENT.VILLE%TYPE) IS
        SELECT NO, NOM FROM E_CLIENT WHERE VILLE = NOM_VILLE;
        NV E_CLIENT.VILLE%TYPE;
BEGIN
    NV := 'Rabat';
    DBMS_OUTPUT.PUT_LINE('Les clients de ' || NV || ' sont : ' );
    FOR CL_RV IN CLIENT_PAR_VILLE(NV) LOOP
        DBMS_OUTPUT.PUT_LINE( 'Client no : ' || CL_RV.NO || ' de nom : ' || CL_RV.NOM );
    END LOOP;
    NV := 'Casablanca';
    DBMS_OUTPUT.PUT_LINE('Les clients de ' || NV || ' sont : ' );
    FOR CL_RV IN CLIENT_PAR_VILLE(NV) LOOP
          DBMS_OUTPUT.PUT_LINE( 'Client no : ' || CL_RV.NO || ' de nom : ' || CL_RV.NOM );
    END LOOP;
END;
/
-------
DECLARE
    CURSOR COMMANDE_DATE_LIV (
        DTD IN DATE,
        DTF IN DATE
    ) IS
        SELECT NO, DATE_COMMANDE, DATE_LIVAISON
        FROM E_COMMANDE
        WHERE DATE_LIVAISON BETWEEN DTD AND DTF;
BEGIN
    DBMS_OUTPUT.PUT_LINE('Les commandes à livrer entre 01/10/2025 et le 30/10/2025 sont :'  );
    FOR COM IN COMMANDE_DATE_LIV(
        DATE '2025-10-01',
        DATE '2025-10-30'
    ) LOOP
        DBMS_OUTPUT.PUT_LINE(
            'Commande no : ' || COM.NO ||
            ' à livrer entre ' || COM.DATE_COMMANDE ||
            ' et ' || COM.DATE_LIVAISON);
    END LOOP;
END;
/


--------
UPDATE E_CLIENT
set ville = 'Rabat'
where ville = 'TANTAN';

-------------------
CURSOR nom_curseur [(parametres)]
    [RETURN ROWTYPE]
IS
    requete_select
FOR UPDATE;
------
UPDATE E_CLIENT
set ville = 'Rabat'
where CURRENT OF CLIENT_RABAT;

--------------------------------------
DECLARE
    CURSOR CLIENT_RABAT IS
        SELECT NO, NOM, VILLE
        FROM E_CLIENT
        WHERE VILLE = 'Rabat'
        FOR UPDATE;

    NC_TANTAN NUMBER(3);

BEGIN
    DBMS_OUTPUT.PUT_LINE(
        'Les clients avant modification: '
    );

    FOR CLR IN CLIENT_RABAT LOOP

        DBMS_OUTPUT.PUT_LINE(
            'Client no : ' || CLR.NO ||
            ' de nom : ' || CLR.NOM ||
            ' et de ville : ' || CLR.VILLE
        );

    END LOOP;

    SELECT COUNT(*)
    INTO NC_TANTAN
    FROM E_CLIENT
    WHERE VILLE = 'TANTAN';

    DBMS_OUTPUT.PUT_LINE(
        'Les clients habitant TANTAN sont en nombre : ' ||
        NC_TANTAN
    );

    -- Modification de la ville Rabat à TANTAN

    FOR CLR IN CLIENT_RABAT LOOP

        UPDATE E_CLIENT
        SET VILLE = 'TANTAN'
        WHERE CURRENT OF CLIENT_RABAT;

    END LOOP;

    COMMIT;

    DBMS_OUTPUT.PUT_LINE(
        'Les clients APRES modification : '
    );

    FOR CLR IN (
        SELECT NO, NOM, VILLE
        FROM E_CLIENT
        WHERE VILLE = 'TANTAN'
    ) LOOP

        DBMS_OUTPUT.PUT_LINE(
            'Client no : ' || CLR.NO ||
            ' de nom : ' || CLR.NOM ||
            ' et de ville : ' || CLR.VILLE
        );

    END LOOP;
END;
/
------------------------------------------------gestion d'exception 
DECLARE
    V_RESULTAT NUMBER;
BEGIN
    V_RESULTAT := 10 / 0;

    DBMS_OUTPUT.PUT_LINE('Résultat : ' || V_RESULTAT);

EXCEPTION
    WHEN ZERO_DIVIDE THEN
        DBMS_OUTPUT.PUT_LINE('Erreur : division par zéro impossible.');
END;
/

-------
DECLARE
    V_NOM E_CLIENT.NOM%TYPE;
BEGIN
    SELECT NOM
    INTO V_NOM
    FROM E_CLIENT
    WHERE NO = 999;

    DBMS_OUTPUT.PUT_LINE('Nom : ' || V_NOM);

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        DBMS_OUTPUT.PUT_LINE('Aucun client trouvé.');
END;
/
------
DECLARE
    V_AGE NUMBER := 15;
    AGE_INSUFFISANT EXCEPTION;
BEGIN
    IF V_AGE < 18 THEN
        RAISE AGE_INSUFFISANT;
    END IF;

    DBMS_OUTPUT.PUT_LINE('Accès autorisé.');

EXCEPTION
    WHEN AGE_INSUFFISANT THEN
        DBMS_OUTPUT.PUT_LINE('Age insuffisant.');

    WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('Code : ' || SQLCODE);
        DBMS_OUTPUT.PUT_LINE('Message : ' || SQLERRM);
END;
/


------
DECLARE
    -- Déclaration des variables et exceptions
BEGIN
    -- Instructions principales

EXCEPTION
    WHEN exception1 THEN
        -- Traitement de la première exception

    WHEN exception2 OR exception3 THEN
        -- Traitement de plusieurs exceptions

    WHEN OTHERS THEN
        -- Traitement des autres erreurs
END;
/
------------------------------
CREATE OR REPLACE PROCEDURE nom_procedure
[(parametres)]
[AUTHID CURRENT_USER | DEFINER]
IS
    -- Déclarations
BEGIN
    -- Instructions
END;
/

---------------------------
CREATE OR REPLACE PROCEDURE TESTS_PARAMS
(
    V1 IN NUMBER,
    V2 OUT NUMBER,
    V3 IN OUT NUMBER,
    V4 IN OUT NOCOPY NUMBER
)
IS
BEGIN
    DBMS_OUTPUT.PUT_LINE('DEBUT TESTS_PARAMS');
    DBMS_OUTPUT.PUT_LINE('Valeur de V1 : ' || V1);
    V2 := 20;
    DBMS_OUTPUT.PUT_LINE('Valeur de V2 : ' || V2);
    V3 := 30;
    DBMS_OUTPUT.PUT_LINE('Valeur de V3 : ' || V3);
    V4 := 40;
    DBMS_OUTPUT.PUT_LINE('Valeur de V4 : ' || V4);
    DBMS_OUTPUT.PUT_LINE('FIN TESTS_PARAMS');
END;
/
DECLARE
    T1 NUMBER := 100;
    T2 NUMBER := 100;
    T3 NUMBER := 100;
    T4 NUMBER := 100;
BEGIN
    TESTS_PARAMS(T1, T2, T3, T4);

    DBMS_OUTPUT.PUT_LINE('T1 : ' || T1);
    DBMS_OUTPUT.PUT_LINE('T2 : ' || T2);
    DBMS_OUTPUT.PUT_LINE('T3 : ' || T3);
    DBMS_OUTPUT.PUT_LINE('T4 : ' || T4);
END;
/
---------------------------------------------
CREATE OR REPLACE PROCEDURE AFFICHER_CLIENT(
    P_NO IN E_CLIENT.NO%TYPE
)
IS
    V_NOM      E_CLIENT.NOM%TYPE;
    V_PRENOM   E_CLIENT.PRENOM%TYPE;
    V_VILLE    E_CLIENT.VILLE%TYPE;
    V_ADRESSE  E_CLIENT.ADRESSE%TYPE;
BEGIN
    SELECT NOM, PRENOM, VILLE, ADRESSE
    INTO V_NOM, V_PRENOM, V_VILLE, V_ADRESSE
    FROM E_CLIENT
    WHERE NO = P_NO;

    DBMS_OUTPUT.PUT_LINE('Informations du client');
    DBMS_OUTPUT.PUT_LINE('Numéro : ' || P_NO);
    DBMS_OUTPUT.PUT_LINE('Nom : ' || V_NOM);
    DBMS_OUTPUT.PUT_LINE('Prénom : ' || V_PRENOM);
    DBMS_OUTPUT.PUT_LINE('Ville : ' || V_VILLE);
    DBMS_OUTPUT.PUT_LINE('Adresse : ' || V_ADRESSE);

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        DBMS_OUTPUT.PUT_LINE('Client inexistant.');

    WHEN TOO_MANY_ROWS THEN
        DBMS_OUTPUT.PUT_LINE('Plusieurs clients correspondent à ce numéro.');
END;
/
BEGIN
    AFFICHER_CLIENT(301);
END;
/
-----------------------procedure
CREATE OR REPLACE PROCEDURE TOTAL_CLIENT(
    NCL     IN  NUMBER,
    NOMBCOM OUT NUMBER,
    TOTALCL OUT NUMBER
)
IS
BEGIN
    SELECT COUNT(*), NVL(SUM(TOTAL), 0)
    INTO NOMBCOM, TOTALCL
    FROM E_COMMANDE
    WHERE CLIENT_NO = NCL;
END TOTAL_CLIENT;
/
--------------------appel procedure 
DECLARE
    V_NCL   NUMBER := 201;
    V_NCOM  NUMBER;
    V_TOTAL NUMBER;
BEGIN
    TOTAL_CLIENT(V_NCL, V_NCOM, V_TOTAL);

    DBMS_OUTPUT.PUT_LINE('Client numéro : ' || V_NCL);
    DBMS_OUTPUT.PUT_LINE('Nombre de commandes : ' || V_NCOM);
    DBMS_OUTPUT.PUT_LINE('Total des commandes : ' || V_TOTAL);
END;
/
--------------------------pocedure
CREATE OR REPLACE PROCEDURE MODIFIER_ADRESSE(
    P_NO       IN E_CLIENT.NO%TYPE,
    P_ADRESSE  IN E_CLIENT.ADRESSE%TYPE,
    P_VILLE    IN E_CLIENT.VILLE%TYPE
)
IS
BEGIN
    UPDATE E_CLIENT
    SET ADRESSE = P_ADRESSE,
        VILLE = P_VILLE
    WHERE NO = P_NO;

    IF SQL%ROWCOUNT = 0 THEN
        DBMS_OUTPUT.PUT_LINE('Client introuvable.');
    ELSE
        DBMS_OUTPUT.PUT_LINE('Adresse du client modifiée.');
    END IF;

END;
/
--------------------
BEGIN
    MODIFIER_ADRESSE(202,'Avenue Mohammed V','Casablanca');
    COMMIT;
END;
/

select * from E_client where NO = 201;

-----procedure
CREATE OR REPLACE PROCEDURE AUGMENTER_SALAIRE(P_TAUX IN NUMBER)
IS
BEGIN
    IF P_TAUX <= 0 THEN
        RAISE_APPLICATION_ERROR( -20003, 'Le taux doit être strictement positif.');
    END IF;
    UPDATE E_EMPLOYE
    SET SALAIRE = SALAIRE * (1 + P_TAUX / 100);
    DBMS_OUTPUT.PUT_LINE(  SQL%ROWCOUNT || ' employé(s) concerné(s).');

END;
/
----appel
BEGIN
    AUGMENTER_SALAIRE(10);
    COMMIT;
END;
/

select * from E_employe;


-----------------------fonctions
CREATE OR REPLACE FUNCTION NOM_COMPLET_CLIENT(P_NO IN E_CLIENT.NO%TYPE)
RETURN VARCHAR2
IS
    V_NOM_COMPLET VARCHAR2(200);
BEGIN
    SELECT NOM || ' ' || PRENOM
    INTO V_NOM_COMPLET
    FROM E_CLIENT
    WHERE NO = P_NO;

    RETURN V_NOM_COMPLET;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RETURN 'Client introuvable';
END;
/
------appel 1
SET SERVEROUTPUT ON;
BEGIN
    DBMS_OUTPUT.PUT_LINE(NOM_COMPLET_CLIENT(201));
END;
/
----appel 2
SELECT NO, NOM, PRENOM,NOM_COMPLET_CLIENT(NO) AS NOM_COMPLET
FROM E_CLIENT;


--------------------------------------------
CREATE OR REPLACE FUNCTION NB_COMMANDES_CLIENT(P_CLIENT_NO IN E_COMMANDE.CLIENT_NO%TYPE)
RETURN NUMBER
IS
    V_NOMBRE NUMBER;
BEGIN
    SELECT COUNT(*)
    INTO V_NOMBRE
    FROM E_COMMANDE
    WHERE CLIENT_NO = P_CLIENT_NO;

    RETURN V_NOMBRE;
END;
/
------
BEGIN
    DBMS_OUTPUT.PUT_LINE(
        'Nombre de commandes : ' ||
        NB_COMMANDES_CLIENT(201)
    );
END;
/