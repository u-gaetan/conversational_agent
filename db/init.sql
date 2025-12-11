-- NETTOYAGE (Si on relance)
DROP VIEW IF EXISTS vue_carbone_complete;
DROP TABLE IF EXISTS Conso, FE, AFS, Filiales, Activites, Scopes, Annees CASCADE;

-- 1. CRÉATION DES TABLES DE DIMENSION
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
    nomScope VARCHAR(50) NOT NULL -- Ex: Scope 1, Scope 2...
);

-- 2. LA TABLE DE LIAISON (AFS = Activité - Filiale - Scope)
CREATE TABLE AFS (
    id SERIAL PRIMARY KEY,
    id_Activite INT REFERENCES Activites(id),
    id_Filiale INT REFERENCES Filiales(id),
    id_Scope INT REFERENCES Scopes(id)
);

-- 3. LES TABLES DE FAITS (Conso et FE)
CREATE TABLE Conso (
    id SERIAL PRIMARY KEY,
    id_annee INT REFERENCES Annees(id),
    idAFS INT REFERENCES AFS(id),
    valeur DECIMAL(15, 2) NOT NULL -- La quantité consommée (ex: kWh, litres)
);

CREATE TABLE FE (
    id SERIAL PRIMARY KEY,
    idAFS INT REFERENCES AFS(id),
    id_annee INT REFERENCES Annees(id),
    valeur DECIMAL(15, 5) NOT NULL -- Le Facteur d'émission (ex: kgCO2/kWh)
);

-- 4. INSERTION DE DONNÉES FICTIVES (Seed Data)

-- Annees
INSERT INTO Annees (annee) VALUES (2022), (2023);

-- Filiales
INSERT INTO Filiales (nomFiliale) VALUES ('Siège Paris'), ('Usine Lyon'), ('Logistique Bordeaux');

-- Scopes
INSERT INTO Scopes (nomScope) VALUES ('Scope 1'), ('Scope 2'), ('Scope 3');

-- Activites
INSERT INTO Activites (nomActivite) VALUES 
('Consommation Électrique'), -- Scope 2
('Chauffage Gaz'),           -- Scope 1
('Flotte Véhicules Diesel'), -- Scope 1
('Achats de Services');      -- Scope 3

-- Création des combinaisons AFS (On mappe les IDs)
-- ID 1: Siège Paris - Elec - Scope 2
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (1, 1, 2);
-- ID 2: Siège Paris - Gaz - Scope 1
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (1, 2, 1);
-- ID 3: Usine Lyon - Elec - Scope 2
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (2, 1, 2);
-- ID 4: Usine Lyon - Diesel - Scope 1
INSERT INTO AFS (id_Filiale, id_Activite, id_Scope) VALUES (2, 3, 1);

-- Données pour 2023 (ID Annee = 2)
-- FE (Facteurs d'émission fictifs en kgCO2/unité)
INSERT INTO FE (idAFS, id_annee, valeur) VALUES 
(1, 2, 0.052), -- Elec Paris (Faible car nucléaire)
(2, 2, 0.205), -- Gaz
(3, 2, 0.052), -- Elec Lyon
(4, 2, 2.540); -- Diesel

INSERT INTO FE (idAFS, id_annee, valeur) VALUES 
(1, 1, 0.052), 
(2, 1, 0.205), 
(3, 1, 0.052), 
(4, 1, 2.540);

-- Conso (Consommations fictives)
INSERT INTO Conso (idAFS, id_annee, valeur) VALUES 
(1, 2, 50000), -- 50 000 kWh Elec Paris
(2, 2, 15000), -- 15 000 kWh Gaz Paris
(3, 2, 120000), -- 120 000 kWh Elec Lyon
(4, 2, 5000);   -- 5 000 Litres Diesel Lyon

INSERT INTO Conso (idAFS, id_annee, valeur) VALUES 
(1, 1, 48000), -- 2022 (id_annee=1)
(2, 1, 14000), 
(3, 1, 110000), 
(4, 1, 4500);

-- 5. LA VUE CALCULÉE
-- Création de la SUPER VUE
CREATE VIEW vue_carbone_complete AS
SELECT 
    -- Les Dimensions (Le Contexte)
    an.annee,
    fil.nomFiliale,
    act.nomActivite,
    sc.nomScope,
    
    -- Les Métriques (Les Chiffres)
    c.valeur as conso_quantite,           -- La conso brute (ex: 50000)
    
    CASE 
        WHEN act.nomActivite LIKE '%Elec%' THEN 'kWh'
        WHEN act.nomActivite LIKE '%Gaz%' THEN 'kWh'
        ELSE 'Litres'
    END as unite,                         -- L'unité (pour que l'IA comprenne)
    
    f.valeur as facteur_emission,         -- Le FE (ex: 0.052)
    
    (c.valeur * f.valeur) as total_co2_kg -- Le Calcul déjà fait !
    
FROM Conso c
-- Jointure cruciale : On lie la Conso au FE correspondant (Même Activité, Même Année)
JOIN FE f ON c.idAFS = f.idAFS AND c.id_annee = f.id_annee
JOIN AFS a ON c.idAFS = a.id
JOIN Activites act ON a.id_Activite = act.id
JOIN Filiales fil ON a.id_Filiale = fil.id
JOIN Scopes sc ON a.id_Scope = sc.id
JOIN Annees an ON c.id_annee = an.id;

-- 6. SÉCURITÉ AGENT
CREATE USER agent_ia WITH PASSWORD 'agent_secret';
GRANT CONNECT ON DATABASE carbon_data TO agent_ia;
GRANT USAGE ON SCHEMA public TO agent_ia;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO agent_ia;