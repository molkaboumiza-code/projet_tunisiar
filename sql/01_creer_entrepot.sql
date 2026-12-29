DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path TO dw;

CREATE TABLE dim_date (
    id_date integer PRIMARY KEY,
    -- Corrigé : UNIQUE, une date existe une seule fois
    date_complete date NOT NULL UNIQUE,
    jour integer NOT NULL,
    nom_jour varchar(10) NOT NULL,
    mois integer NOT NULL,
    nom_mois varchar(10) NOT NULL,
    trimestre integer NOT NULL,
    annee integer NOT NULL,
    saison varchar(10) NOT NULL,
    type_jour varchar(10) NOT NULL
);

CREATE TABLE dim_aeroport (
    id_aeroport integer PRIMARY KEY,
    code_iata varchar(3) NOT NULL UNIQUE,
    nom varchar(150) NOT NULL,
    ville varchar(100) NOT NULL,
    pays varchar(100) NOT NULL
);

CREATE TABLE dim_avion (
    id_avion integer PRIMARY KEY,
    code_avion varchar(20) NOT NULL UNIQUE,
    -- Corrigé : 100 caractères au lieu de 20
    modele varchar(100) NOT NULL
);

CREATE TABLE dim_heure (
    id_heure integer PRIMARY KEY,
    heure integer NOT NULL UNIQUE,
    tranche varchar(20) NOT NULL
);

CREATE TABLE dim_meteo (
    id_meteo integer PRIMARY KEY,
    pluie varchar(20) NOT NULL,
    vent varchar(20) NOT NULL,
    UNIQUE (pluie, vent)
);

CREATE TABLE fait_vol (
    id_vol varchar(30) PRIMARY KEY,
    id_date integer NOT NULL REFERENCES dim_date,
    id_heure integer NOT NULL REFERENCES dim_heure,
    id_aeroport_depart integer NOT NULL REFERENCES dim_aeroport,
    id_aeroport_arrivee integer NOT NULL REFERENCES dim_aeroport,
    id_avion integer NOT NULL REFERENCES dim_avion,
    id_meteo integer NOT NULL REFERENCES dim_meteo,
    retard_minutes integer NOT NULL,
    duree_prevue integer NOT NULL,
    est_en_retard integer NOT NULL
);

CREATE TABLE fait_meteo_jour (
    id_date integer NOT NULL REFERENCES dim_date,
    id_aeroport integer NOT NULL REFERENCES dim_aeroport,
    pluie_mm numeric(6,1) NOT NULL,
    vent_kmh numeric(6,1) NOT NULL,
    PRIMARY KEY (id_date, id_aeroport)
);

CREATE INDEX idx_fait_heure ON fait_vol (id_heure);
-- Corrigé : id_date au lieu de id_heure
CREATE INDEX idx_fait_date ON fait_vol (id_date);
CREATE INDEX idx_fait_depart ON fait_vol (id_aeroport_depart);
CREATE INDEX idx_fait_arrivee ON fait_vol (id_aeroport_arrivee);
-- Corrigé : id_avion au lieu de id_meteo
CREATE INDEX idx_fait_avion ON fait_vol (id_avion);
-- Ajouté : l'index de la météo
CREATE INDEX idx_fait_meteo ON fait_vol (id_meteo);

CREATE VIEW vue_vols AS
SELECT f.id_vol, d.date_complete, d.annee, d.trimestre, d.mois, d.nom_mois,
       d.nom_jour, d.saison, d.type_jour, h.heure, h.tranche,
       dep.code_iata || ' - ' || dep.ville AS depart, dep.pays AS pays_depart,
       -- Corrigé : arr.ville au lieu de dep.ville
       arr.code_iata || ' - ' || arr.ville AS arrivee, arr.pays AS pays_arrivee,
       a.modele, m.pluie, m.vent,
       f.retard_minutes, f.duree_prevue, f.est_en_retard
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
JOIN dim_heure h ON h.id_heure = f.id_heure
JOIN dim_aeroport dep ON dep.id_aeroport = f.id_aeroport_depart
JOIN dim_aeroport arr ON arr.id_aeroport = f.id_aeroport_arrivee
JOIN dim_avion a ON a.id_avion = f.id_avion
JOIN dim_meteo m ON m.id_meteo = f.id_meteo;

CREATE VIEW vue_mois AS
SELECT annee, mois, ROUND(retard_moyen, 1) AS retard_moyen, ROUND(pluie_moyenne, 1) AS pluie_moyenne
FROM (
    SELECT d.annee, d.mois, AVG(f.retard_minutes) AS retard_moyen
    FROM fait_vol f JOIN dim_date d ON d.id_date = f.id_date
    GROUP BY d.annee, d.mois
) AS retards
JOIN (
    SELECT d.annee, d.mois, AVG(m.pluie_mm) AS pluie_moyenne
    FROM fait_meteo_jour m JOIN dim_date d ON d.id_date = m.id_date
    GROUP BY d.annee, d.mois
) AS pluies
USING (annee, mois);