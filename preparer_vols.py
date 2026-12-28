import os
import pandas as pd
from pygrametl.datasources import CSVSource, FilteringSource


SOURCE = "donnees/Train.csv"
DOSSIER = "donnees/brut"
HISTORIQUE = "donnees/brut/vols_historique.csv"
NOUVEAUX = "donnees/vols_nouveaux.csv"

# ID = identifiant, DATOP = date, FLTID = numéro du vol, DEPSTN = départ, ARRSTN = arrivée, STD = départ prévu, STA = arrivée prévue, STATUS = statut, AC = avion, target = retard en minutes.

COLONNES = ["ID", "DATOP", "FLTID", "DEPSTN", "ARRSTN", "STD", "STA", "STATUS", "AC", "target"]

def extraire_mois(row):
    morceaux = row["DATOP"].split("-")
    if len(morceaux) == 3 and len(morceaux[0]) == 4 and len(morceaux[1]) == 2 and "01" <= morceaux[1] <= "12":
        row["mois"] = morceaux[0] + "-" + morceaux[1]
    else:
        row["mois"] = ""
def est_dernier_mois(row):
    return row["mois"] == dernier_mois

def est_historique(row):
    return row ["mois"] != dernier_mois

os.makedirs(DOSSIER , exist_ok=True)

if not os.path.exists(SOURCE):
    raise SystemExit("Fichier introuvable : place Train.csv dans le dossier donnees")

fichier = open(SOURCE, "r", 16384, encoding="utf-8")

source = CSVSource(fichier, delimiter=",")

manquantes = [colonne for colonne in COLONNES if colonne not in source.fieldnames]

if manquantes :
        raise SystemExit(f"Colonnes manquantes : {manquantes}. Colonnes trouvées : {source.fieldnames}")

vols = [row for row in source]

fichier.close()

for row in vols:
     extraire_mois(row)

dernier_mois = max([row["mois"] for row in vols]) 

historique = list(FilteringSource(source=vols, filter=est_historique))
nouveaux = list(FilteringSource(source=vols, filter=est_dernier_mois))

pd.DataFrame(historique, columns=COLONNES).to_csv(HISTORIQUE, index=False)

pd.DataFrame(nouveaux ,columns=COLONNES).to_csv(NOUVEAUX, index=False)

print(f"Total : {len(vols)} vols")

print(f"À charger maintenant : {len(historique)} vols dans {HISTORIQUE}")

print(f"À garder pour le sprint 8 : {len(nouveaux)} vols ({dernier_mois}) dans {NOUVEAUX}")
