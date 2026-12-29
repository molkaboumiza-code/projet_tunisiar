import os
from datetime import datetime
from etl.extraction import extraire_vols, extraire_aeroports, extraire_modeles, extraire_meteo, extraire_jours_feries
from etl.nettoyage import nettoyer_vols, ajouter_meteo, mettre_en_forme, mettre_meteo_en_forme
from etl.chargement import charger
FICHIER_VOLS = "donnees/propre/vols_propres.csv"
FICHIER_METEO = "donnees/propre/meteo_propre.csv"
os.makedirs("donnees/propre", exist_ok=True)
# ===== ÉTAPE 1 : EXTRACT =====

print("1/4 Extraction des vols, aéroports et avions...")
vols = extraire_vols()
aeroports = extraire_aeroports()
modeles = extraire_modeles()
# ===== ÉTAPE 2 : TRANSFORM, nettoyer les vols =====

print("2/4 Nettoyage...")
propres, journal = nettoyer_vols(vols)
for etape in journal:
    print("  ", etape, ":", journal[etape])
# ===== ÉTAPE 3 : TRANSFORM, ajouter la météo =====
print("3/4 Météo et jours fériés...")
connus = list(aeroports["code_iata"])
departs = propres["DEPSTN"].value_counts()
codes = []
for code in departs.index:
    if code in connus and len(codes) < 10:
        codes.append(code)
debut = propres["DATOP"].min().strftime("%Y-%m-%d")
fin = propres["DATOP"].max().strftime("%Y-%m-%d")
meteo = extraire_meteo(aeroports, codes, debut, fin)
annees = propres["DATOP"].dt.year.unique().tolist()
jours_feries = extraire_jours_feries(annees)
meteo_propre = mettre_meteo_en_forme(meteo)
meteo_propre.to_csv(FICHIER_METEO, index=False)
vols_meteo = ajouter_meteo(propres, meteo)
vols_propres = mettre_en_forme(vols_meteo)
vols_propres.to_csv(FICHIER_VOLS, index=False)
# ===== ÉTAPE 4 : LOAD =====
print("4/4 Chargement dans PostgreSQL...")
nouveaux_vols, nouveaux_releves = charger(FICHIER_VOLS, FICHIER_METEO, aeroports, modeles, jours_feries)
print("Terminé :", nouveaux_vols, "nouveaux vols et", nouveaux_releves, "relevés météo chargés.")
# ===== JOURNAL =====
moment = datetime.now().strftime("%Y-%m-%d %H:%M")
fichier = open("journal_etl.txt", "a", encoding="utf-8")
fichier.write(moment + " : " + str(nouveaux_vols) + " vols, " + str(nouveaux_releves) + " relevés météo\n")
fichier.close()
