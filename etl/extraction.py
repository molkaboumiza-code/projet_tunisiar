import os
import time
import holidays
import pandas as pd
import requests
from pygrametl.datasources import CSVSource, FilteringSource

DOSSIER = "donnees/brut/"
URL_AEROPORTS = "https://davidmegginson.github.io/ourairports-data/airports.csv"
URL_PAYS = "https://davidmegginson.github.io/ourairports-data/countries.csv"
URL_METEO = "https://archive-api.open-meteo.com/v1/archive"
URL_AVIONS = "https://en.wikipedia.org/wiki/List_of_aircraft_type_designators"
ENTETES = {"User-Agent": "ProjetDWH-Etudiant/1.0 (projet universitaire)"}


def lire_csv(chemin):
    fichier = open(chemin, "r", 16384, encoding="utf-8")
    lignes = [row for row in CSVSource(fichier, delimiter=",")]
    fichier.close()
    return lignes


def telecharger(url, nom):
    chemin = DOSSIER + nom
    if not os.path.exists(chemin):
        reponse = requests.get(url, headers=ENTETES, timeout=60)
        reponse.raise_for_status()
        fichier = open(chemin, "wb")
        fichier.write(reponse.content)
        fichier.close()
    return chemin


def extraire_vols():
    lignes = []
    for nom in sorted(os.listdir(DOSSIER)):
        if nom.startswith("vols"):
            lignes = lignes + lire_csv(DOSSIER + nom)
    if len(lignes) == 0:
        raise FileNotFoundError("Aucun fichier vols*.csv dans donnees/brut")
    return pd.DataFrame(lignes).replace("", float("nan"))


def est_utile(row):
    return row["iata_code"] != "" and row["type"] != "closed"


def nettoyer_ville(ville):
    ville = ville.split("(")[0].split(",")[0].strip()
    if ville == "":
        return "Inconnu"
    return ville


def extraire_aeroports():
    noms_pays = {}
    for row in lire_csv(telecharger(URL_PAYS, "pays.csv")):
        noms_pays[row["code"]] = row["name"]
    lignes = lire_csv(telecharger(URL_AEROPORTS, "aeroports.csv"))
    resultat = []
    for row in FilteringSource(source=lignes, filter=est_utile):
        aeroport = {"code_iata": row["iata_code"], "nom": row["name"], "latitude": row["latitude_deg"], "longitude": row["longitude_deg"]}
        aeroport["ville"] = nettoyer_ville(row["municipality"])
        aeroport["pays"] = noms_pays.get(row["iso_country"], "Inconnu")
        resultat.append(aeroport)
    return pd.DataFrame(resultat).drop_duplicates("code_iata")


def extraire_meteo(aeroports, codes, debut, fin):
    chemin = DOSSIER + "meteo.csv"
    if os.path.exists(chemin):
        meteo = pd.read_csv(chemin)
        manquants = [code for code in codes if code not in list(meteo["code_iata"])]
        if len(manquants) == 0 and meteo["date"].max() >= fin:
            return meteo
    lignes = []
    for i, aeroport in aeroports.iterrows():
        if aeroport["code_iata"] in codes:
            print("   Météo de", aeroport["code_iata"])
            parametres = {"latitude": aeroport["latitude"], "longitude": aeroport["longitude"], "start_date": debut, "end_date": fin, "daily": "precipitation_sum,wind_speed_10m_max", "timezone": "auto"}
            reponse = requests.get(URL_METEO, params=parametres, timeout=60)
            reponse.raise_for_status()
            jours = reponse.json()["daily"]
            for j in range(len(jours["time"])):
                lignes.append({"code_iata": aeroport["code_iata"], "date": jours["time"][j], "pluie_mm": jours["precipitation_sum"][j], "vent_kmh": jours["wind_speed_10m_max"][j]})
            time.sleep(20)
    meteo = pd.DataFrame(lignes)
    meteo.to_csv(chemin, index=False)
    return meteo


def extraire_modeles():
    chemin = telecharger(URL_AVIONS, "avions.html")
    tableau = pd.read_html(chemin, match="Airbus A320", encoding="utf-8")[0]
    tableau.columns = ["icao", "iata", "modele"]
    modeles = {}
    for i, ligne in tableau.iterrows():
        nom = str(ligne["modele"]).split("[")[0].strip()
        modeles[str(ligne["iata"]).strip()] = nom
    return modeles


def extraire_jours_feries(annees):
    return set(holidays.country_holidays("TN", years=annees))


if __name__ == "__main__":
    vols = extraire_vols()
    print("Vols :", vols.shape)
    print(vols.isna().sum())
    print("Lignes en double :", vols.duplicated().sum())
    print(vols["DEPSTN"].value_counts().tail(15))
    print("Aéroports :", len(extraire_aeroports()))
    print("Modèles d'avions :", len(extraire_modeles()))
    print("Jours fériés 2016-2018 :", len(extraire_jours_feries([2016, 2017, 2018])))