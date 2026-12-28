import pandas as pd
import numpy as np
CORRECTIONS = {"TUNIS": "TUN", "ORLY": "ORY", "DJERBA": "DJE"}
RETARD_MAX = 1440
SEUIL_RETARD = 15

def corriger_date(texte):
    if pd.isnull(texte):
        return None
    morceaux = texte.strip().split("/")
    if len(morceaux) == 3:
        return morceaux[2] + "-" + morceaux[1] + "-" + morceaux[0]
    return texte.strip()

# Son rôle : tun, TUNIS et TUN deviennent le même aéroport.
def corriger_code(code):
    if pd.isnull(code):
        return "XXX"
    code = code.strip().upper()
    #envoyer la correction de code sinon le code
    return CORRECTIONS.get(code, code)


# Son rôle : Sert à compter les fautes avant de les corriger
def trouver_faute(code):
    if not pd.isnull(code) and code != corriger_code(code):
        return code
   
def corriger_heure(texte):
    if pd.isnull(texte):
        return None
    return texte.replace(".", ":")

# Son rôle : Range un nombre dans une catégorie de dim_meteo

def classer_pluie(mm):
    if pd.isnull(mm):
        return "Inconnu"
    if mm <= 1:
        return "Sec"
    if mm <= 10:
        return "Pluie légère"
    return "Forte pluie"


# Son rôle : Range un nombre dans une catégorie de dim_meteo
def classer_vent(kmh):
    if pd.isnull(kmh):
        return "Inconnu"
    if kmh <= 20:
        return "Vent faible"
    if kmh <= 40:
        return "Vent modéré"
    return "Vent fort"

def nettoyer_vols(vols):
    df = vols.copy()
    journal = {"Lignes au départ": len(df)}
        # --- Doublons ---

    doublons = df[df.duplicated(subset=["ID"])]
    journal["Doublons supprimés"] = len(doublons)
    df = df.drop_duplicates(subset=["ID"])
    sauf_id = ["DATOP", "FLTID", "DEPSTN", "ARRSTN", "STD", "STA", "STATUS", "AC", "target"]
    doublons_sauf_id = df[df.duplicated(subset=sauf_id)]
    journal["Vols identiques avec un autre ID (gardés)"] = len(doublons_sauf_id)
        # --- Dates ---

    df["DATOP"] = pd.to_datetime(df["DATOP"].apply(corriger_date), format="%Y-%m-%d", errors="coerce")
    journal["Lignes sans date supprimées"] = len(df[df["DATOP"].isnull()])
    df = df.dropna(subset=["DATOP"])
        # --- Codes d'aéroport ---
    fautes_depart = df["DEPSTN"].apply(trouver_faute).dropna()
    fautes_arrivee = df["ARRSTN"].apply(trouver_faute).dropna()
    journal["Codes d'aéroport corrigés"] = len(fautes_depart) + len(fautes_arrivee)
    df["DEPSTN"] = df["DEPSTN"].apply(corriger_code)
    df["ARRSTN"] = df["ARRSTN"].apply(corriger_code)
       # --- Retards ---

    df["target"] = pd.to_numeric(df["target"], errors="coerce")
    journal["Retards manquants supprimés"] = len(df[df["target"].isnull()])
    df = df.dropna(subset=["target"])
    impossibles = df[(df["target"] < 0) | (df["target"] > RETARD_MAX)]
    journal["Retards impossibles supprimés"] = len(impossibles)
    df = df[(df["target"] >= 0) & (df["target"] <= RETARD_MAX)]
    # --- Valeurs aberrantes avec l'IQR ---
    Q1 = df["target"].quantile(0.25)
    Q3 = df["target"].quantile(0.75)
    IQR = Q3 - Q1
    borne_inf = Q1 - 1.5 * IQR
    borne_sup = Q3 + 1.5 * IQR
    val_ab = df[(df["target"] < borne_inf) | (df["target"] > borne_sup)]
    journal["Grands retards selon l'IQR (gardés)"] = len(val_ab)
    # --- Avions ---
    journal["Avions remplacés par Inconnu"] = len(df[df["AC"].isnull()])
    df["AC"] = df["AC"].fillna("Inconnu").str.strip()
    # --- Heures et durées ---
    df["STD"] = pd.to_datetime(df["STD"].apply(corriger_heure), format="mixed", errors="coerce")
    df["STA"] = pd.to_datetime(df["STA"].apply(corriger_heure), format="mixed", errors="coerce")
    df["heure"] = df["STD"].dt.hour.fillna(-1).astype(int)
    df["duree"] = (df["STA"] - df["STD"]).dt.total_seconds() / 60
    mediane = df["duree"].median()
    a_remplir = df["duree"].isnull() | (df["duree"] <= 0) | (df["duree"] > 900)
    journal["Durées remplies par la médiane"] = len(df[a_remplir])
    df["duree"] = np.where(a_remplir, mediane, df["duree"])
    journal["Lignes propres"] = len(df)
    return df, journal

# ===== 3. AJOUTER LA MÉTÉO AUX VOLS =====
def ajouter_meteo(df, meteo):
    meteo = meteo.copy()
    meteo["date"] = pd.to_datetime(meteo["date"])
    df = df.merge(meteo, how="left", left_on=["DEPSTN", "DATOP"], right_on=["code_iata", "date"])
    df["pluie"] = df["pluie_mm"].apply(classer_pluie)
    df["vent"] = df["vent_kmh"].apply(classer_vent)
    return df

# ===== 4. PRÉPARER LE FICHIER DES VOLS =====
def mettre_en_forme(df):
    propre = pd.DataFrame()
    propre["id_vol"] = df["ID"].str.strip()
    propre["date_complete"] = df["DATOP"].dt.strftime("%Y-%m-%d")
    propre["heure"] = df["heure"]
    propre["code_depart"] = df["DEPSTN"]
    propre["code_arrivee"] = df["ARRSTN"]
    propre["code_avion"] = df["AC"]
    propre["pluie"] = df["pluie"]
    propre["vent"] = df["vent"]
    propre["retard_minutes"] = df["target"].round().astype(int)
    propre["duree_prevue"] = df["duree"].round().astype(int)
    propre["est_en_retard"] = np.where(df["target"] > SEUIL_RETARD, 1, 0)
    return propre
# ===== 5. PRÉPARER LE FICHIER DE LA MÉTÉO =====
def mettre_meteo_en_forme(meteo):
    propre = meteo.dropna(subset=["pluie_mm", "vent_kmh"])
    propre = propre.drop_duplicates(subset=["code_iata", "date"])
    propre = propre.rename(columns={"date": "date_complete"})
    return propre[["code_iata", "date_complete", "pluie_mm", "vent_kmh"]].round(1)






