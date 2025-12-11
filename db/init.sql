-- init.sql

-- 1. Nettoyage préventif
DROP VIEW IF EXISTS vue_carbone_complete;
DROP TABLE IF EXISTS Conso, FE, AFS, Filiales, Activites, Scopes, Annees CASCADE;

-- 2. Création des Tables
CREATE TABLE Annees (
    id SERIAL PRIMARY KEY,
    annee INT NOT NULL UNIQUE
);

CREATE TABLE Activites (
    id SERIAL PRIMARY KEY,
    nomActivite VARCHAR(100) NOT NULL
);

CREATE TABLE Filiales (
    id SERIAL PRIMARY KEY,
    nomFiliale VARCHAR(100) NOT NULL
);

CREATE TABLE Scopes (
    id SERIAL PRIMARY KEY,
    nomScope VARCHAR(50) NOT NULL
);

CREATE TABLE AFS (
    id SERIAL PRIMARY KEY,
    id_Activite INT REFERENCES Activites(id),
    id_Filiale INT REFERENCES Filiales(id),
    id_Scope INT REFERENCES Scopes(id)
);

CREATE TABLE Conso (
    id SERIAL PRIMARY KEY,
    id_annee INT REFERENCES Annees(id),
    idAFS INT REFERENCES AFS(id),
    valeur DECIMAL(15, 2) NOT NULL
);

CREATE TABLE FE (
    id SERIAL PRIMARY KEY,
    idAFS INT REFERENCES AFS(id),
    id_annee INT REFERENCES Annees(id),
    valeur DECIMAL(15, 5) NOT NULL
);

-- 3. Insertion des données (Seed)
INSERT INTO Annees (annee) VALUES (2022), (2023);
INSERT INTO Filiales (nomFiliale) VALUES ('Siège Paris'), ('Usine Lyon'), ('Logistique Bordeaux');
INSERT INTO Scopes (nomScope) VALUES ('Scope 1'), ('Scope 2'), ('Scope 3');
INSERT INTO Activites (nomActivite) VALUES ('Consommation Électrique'), ('Chauffage Gaz'), ('Flotte Véhicules Diesel'), ('Achats de Services');

-- Mapping AFS
-- Paris (1)
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (1, 1, 2); -- Elec
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (1, 2, 1); -- Gaz
-- Lyon (2)
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (2, 1, 2); -- Elec
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (2, 3, 1); -- Diesel

-- FE et Conso (Exemple simplifié)
-- FE 2023
INSERT INTO FE (idAFS, id_annee, valeur) VALUES (1, 2, 0.052), (2, 2, 0.205), (3, 2, 0.052), (4, 2, 2.540);
-- FE 2022
INSERT INTO FE (idAFS, id_annee, valeur) VALUES (1, 1, 0.052), (2, 1, 0.205), (3, 1, 0.052), (4, 1, 2.540);

-- Conso 2023
INSERT INTO Conso (idAFS, id_annee, valeur) VALUES (1, 2, 50000), (2, 2, 15000), (3, 2, 120000), (4, 2, 5000);
-- Conso 2022
INSERT INTO Conso (idAFS, id_annee, valeur) VALUES (1, 1, 48000), (2, 1, 14000), (3, 1, 110000), (4, 1, 6000);

-- 4. CRÉATION DE LA VUE (L'étape manquante)
CREATE VIEW vue_carbone_complete AS
SELECT 
    an.annee,
    fil.nomFiliale,
    act.nomActivite,
    sc.nomScope,
    c.valeur as conso_quantite,
    CASE 
        WHEN act.nomActivite LIKE '%Elec%' THEN 'kWh'
        WHEN act.nomActivite LIKE '%Gaz%' THEN 'kWh'
        ELSE 'Litres'
    END as unite,
    f.valeur as facteur_emission,
    (c.valeur * f.valeur) as total_co2_kg
FROM Conso c
JOIN FE f ON c.idAFS = f.idAFS AND c.id_annee = f.id_annee
JOIN AFS a ON c.idAFS = a.id
JOIN Activites act ON a.id_Activite = act.id
JOIN Filiales fil ON a.id_Filiale = fil.id
JOIN Scopes sc ON a.id_Scope = sc.id
JOIN Annees an ON c.id_annee = an.id;

-- 5. Permissions (Important pour l'utilisateur admin s'il n'est pas superuser, ou autre user)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO admin;