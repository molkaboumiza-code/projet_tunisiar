import os 
import pandas as pd 
import psycopg2
#pour lire le fichier .env
from dotenv import load_dotenv

load_dotenv()

schema = "dw"
def ouvrir_connexion():
    try:
        connexion = psycopg2.connect(
            host=os.getenv("db_hote"),
            port=os.getenv("db_port"),
            dbname=os.getenv("db_nom"),
            user=os.getenv("db_utilisateur"),
            password=os.getenv("db_mot_de_passe"),
            options=f"-c search_path={schema}",


        )
    except (psycopg2.OperationalError, UnicodeDecodeError) as erreur:
         raise ConnectionError("Connexion impossible : vérifie que PostgreSQL est démarré et que .env est correct") from erreur
        
    
    return connexion

def lire_sql(requete):
    connexion = ouvrir_connexion()
    curseur = connexion.cursor()
    curseur.execute(requete)
    colonnes = [colonne[0] for colonne in curseur.description]
    tableau = pd.DataFrame(curseur.fetchall(), columns=colonnes)
    curseur.close()
    connexion.close()
    return tableau
