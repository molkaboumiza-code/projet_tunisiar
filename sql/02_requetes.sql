SET search_path TO dw;
-- ===== REQUÊTE 1 : les KPI généraux =====

SELECT COUNT(*) AS nb_vols,
       ROUND(AVG(retard_minutes), 1) AS retard_moyen,
       ROUND(100.0 * SUM(1 - est_en_retard) / COUNT(*), 1) AS ponctualite
FROM fait_vol;

-- ===== REQUÊTE 2 : quels mois sont les plus en retard ? =====
SELECT d.annee, d.mois, d.nom_mois, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
GROUP BY d.annee, d.mois, d.nom_mois
ORDER BY d.annee, d.mois;
-- ===== REQUÊTE 3 : les 10 aéroports de départ avec le plus de retard =====
SELECT a.code_iata, a.ville, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_aeroport a ON a.id_aeroport = f.id_aeroport_depart
GROUP BY a.code_iata, a.ville
HAVING COUNT(*) >= 30
ORDER BY retard_moyen DESC
LIMIT 10;
-- ===== REQUÊTE 4 : ROLL-UP, du mois vers l'année =====
SELECT d.annee, d.trimestre, d.mois, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
GROUP BY ROLLUP (d.annee, d.trimestre, d.mois)
ORDER BY d.annee, d.trimestre, d.mois;
-- ===== REQUÊTE 5 : CUBE, saison et pluie =====
SELECT d.saison, m.pluie, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
JOIN dim_meteo m ON m.id_meteo = f.id_meteo
GROUP BY CUBE (d.saison, m.pluie)
ORDER BY d.saison, m.pluie;
-- ===== REQUÊTE 6 : SLICE, un seul filtre WHERE d.saison = 'été'. On garde seulement les vols de l'été, puis on calcule le retard moyen de chaque ville, du plus grand au plus petit=====
SELECT a.ville, ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
JOIN dim_aeroport a ON a.id_aeroport = f.id_aeroport_depart
WHERE d.saison = 'été'
GROUP BY a.ville
ORDER BY retard_moyen DESC;

-- ===== REQUÊTE 7 : DICE, plusieurs filtres Un dice (« dé »), c'est couper le cube avec des filtres sur plusieurs dimensions en même temps. On obtient un petit cube.
SELECT a.code_iata, d.nom_mois, ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
JOIN dim_aeroport a ON a.id_aeroport = f.id_aeroport_depart
WHERE d.saison = 'été' AND a.code_iata IN ('TUN', 'ORY')
GROUP BY a.code_iata, d.mois, d.nom_mois
ORDER BY a.code_iata, d.mois;
-- ===== REQUÊTE 8 : les jours fériés sont-ils plus en retard ? =====
SELECT d.type_jour, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_date d ON d.id_date = f.id_date
GROUP BY d.type_jour;
-- ===== REQUÊTE 9 : quel moment de la journée est le pire ? =====
SELECT h.tranche, COUNT(*) AS nb_vols,
       ROUND(AVG(f.retard_minutes), 1) AS retard_moyen
FROM fait_vol f
JOIN dim_heure h ON h.id_heure = f.id_heure
GROUP BY h.tranche
ORDER BY MIN(h.heure);
-- ===== REQUÊTE 10 : pluie et vent par aéroport (2e table de faits) =====
SELECT a.code_iata, a.ville,
       ROUND(AVG(m.pluie_mm), 1) AS pluie_moyenne,
       COUNT(*) FILTER (WHERE m.pluie_mm > 10) AS jours_forte_pluie,
       MAX(m.vent_kmh) AS vent_max
FROM fait_meteo_jour m
JOIN dim_aeroport a ON a.id_aeroport = m.id_aeroport
GROUP BY a.code_iata, a.ville
ORDER BY pluie_moyenne DESC;

-- ===== REQUÊTE 11 : DRILL-ACROSS, comparer les deux faits =====
SELECT * FROM vue_mois ORDER BY annee, mois;














