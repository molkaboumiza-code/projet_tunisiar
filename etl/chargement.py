from datetime import date
import pygrametl
from pygrametl.datasources import CSVSource, SQLSource, TransformingSource
from pygrametl.tables import CachedDimension, FactTable
from config import ouvrir_connexion

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
SAISONS = ["hiver", "hiver", "printemps", "printemps", "printemps", "été", "été", "été", "automne", "automne", "automne", "hiver"]

#à partir d'une seule date, fabriquer les 7 colonnes de temps dont dim_date a besoin
def completer_date(row):
   morceaux = row["date_complete"].split("-")
   row["annee"] = int(morceaux[0])
   row["mois"] = int(morceaux[1])
   row["jour"] = int(morceaux[2])
   row["trimestre"] = (row["mois"] - 1) // 3 + 1
   row["nom_mois"] = MOIS[row["mois"] - 1]
   row["saison"] = SAISONS[row["mois"] - 1]
   numero = date(row["annee"], row["mois"], row["jour"]).weekday()
   row["nom_jour"] = JOURS[numero]

def trouver_type_jour(date_complete, feries):
    if date_complete in feries:
        return "Férié"
    return "Normal"

def trouver_tranche(heure):
    if heure < 0:
        return "Inconnu"
    if heure < 6:
        return "Nuit"
    if heure < 12:
        return "Matin"
    if heure < 18:
        return "Après-midi"
    return "Soir"

def trouver_modele(code_avion, modeles):
    morceaux = code_avion.split()
    if len(morceaux) < 2:
        return "Inconnu"
    code_type = morceaux[1][:3]
    return modeles.get(code_type, "Type " + code_type)


def trouver_aeroport(code, infos):
    if code in infos:
        return infos[code]
    return {"code_iata": code, "nom": "Inconnu", "ville": "Inconnu", "pays": "Inconnu"}

def charger(fichier_vols, fichier_meteo, aeroports, modeles, jours_feries):
    pgconn = ouvrir_connexion()
    #pygrametl pourra écrire dans PostgreSQL
    connection = pygrametl.ConnectionWrapper(pgconn)
    # quand tu crées dim_date, dim_avion ou fait_vol, tu n'écris pas la connexion à chaque fois. pygrametl sait déjà dans quelle base chercher et ajouter les lignes
    connection.setasdefault()
        # --- Déclaration des dimensions ---

    # lookupatts dit comment reconnaître une ligne
    dim_date = CachedDimension(name="dim_date", key="id_date", attributes=["date_complete", "jour", "nom_jour", "mois", "nom_mois", "trimestre", "annee", "saison", "type_jour"], lookupatts=["date_complete"])
    dim_heure = CachedDimension(name="dim_heure", key="id_heure", attributes=["heure", "tranche"], lookupatts=["heure"])
    dim_aeroport = CachedDimension(name="dim_aeroport", key="id_aeroport", attributes=["code_iata", "nom", "ville", "pays"], lookupatts=["code_iata"])
    dim_avion = CachedDimension(name="dim_avion", key="id_avion", attributes=["code_avion", "modele"], lookupatts=["code_avion"])
    dim_meteo = CachedDimension(name="dim_meteo", key="id_meteo", attributes=["pluie", "vent"])

       # --- Déclaration des faits ---
    fait_vol = FactTable(name="fait_vol", keyrefs=["id_vol", "id_date", "id_heure", "id_aeroport_depart", "id_aeroport_arrivee", "id_avion", "id_meteo"], measures=["retard_minutes", "duree_prevue", "est_en_retard"])
    fait_meteo = FactTable(name="fait_meteo_jour", keyrefs=["id_date", "id_aeroport"], measures=["pluie_mm", "vent_kmh"])

    feries = [str(jour) for jour in jours_feries]
    infos = {}
    for i, ligne in aeroports.iterrows():
        infos[ligne["code_iata"]] = {"code_iata": ligne["code_iata"], "nom": ligne["nom"], "ville": ligne["ville"], "pays": ligne["pays"]}
    # Va contenir les vols déjà dans l'entrepôt ; chercher dans un ensemble est très rapide
    deja_charges = set()
    for row in SQLSource(connection=pgconn, query="SELECT id_vol FROM fait_vol", names=["id_vol"]):
        deja_charges.add(row["id_vol"])
    nouveaux_vols = 0
    nouveaux_releves = 0

    # --- Chargement des vols ---
    fichier = open(fichier_vols, "r", 16384, encoding="utf-8")
    vols = TransformingSource(CSVSource(fichier, delimiter=","), completer_date)
    for row in vols:
        if row["id_vol"] not in deja_charges:
            row["type_jour"] = trouver_type_jour(row["date_complete"], feries)
            row["heure"] = int(row["heure"])
            row["tranche"] = trouver_tranche(row["heure"])
            row["modele"] = trouver_modele(row["code_avion"], modeles)
            # Ce que fait la ligne : Cherche la date dans dim_date, l'ajoute si elle n'existe pas, et renvoie sa clé
            row["id_date"] = dim_date.ensure(row)
            row["id_heure"] = dim_heure.ensure(row)
            row["id_aeroport_depart"] = dim_aeroport.ensure(trouver_aeroport(row["code_depart"], infos))
            row["id_aeroport_arrivee"] = dim_aeroport.ensure(trouver_aeroport(row["code_arrivee"], infos))
            row["id_avion"] = dim_avion.ensure(row)
            row["id_meteo"] = dim_meteo.ensure(row)
            #Ajoute le vol dans la table de faits
            fait_vol.insert(row)
            nouveaux_vols = nouveaux_vols + 1
    fichier.close()

    # --- Chargement de la météo ---

    fichier = open(fichier_meteo, "r", 16384, encoding="utf-8")
    releves = TransformingSource(CSVSource(fichier, delimiter=","), completer_date)
    for row in releves:
        row["type_jour"] = trouver_type_jour(row["date_complete"], feries)
        row["id_date"] = dim_date.ensure(row)
        row["id_aeroport"] = dim_aeroport.ensure(trouver_aeroport(row["code_iata"], infos))
        existe = fait_meteo.ensure(row)
        if not existe:
            nouveaux_releves = nouveaux_releves + 1
    fichier.close()

    connection.commit()
    connection.close()
    return nouveaux_vols, nouveaux_releves


