import matplotlib.pyplot as plt

NOMS_MOIS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
ORDRE_PLUIE = ["Sec", "Pluie légère", "Forte pluie"]
ORDRE_TRANCHES = ["Nuit", "Matin", "Après-midi", "Soir"]


def calculer_moyennes(vols, colonne, ordre):
    noms = []
    moyennes = []
    for categorie in ordre:
        groupe = vols[vols[colonne] == categorie]
        if len(groupe) > 0:
            noms.append(categorie)
            moyennes.append(groupe["retard_minutes"].mean())
    return noms, moyennes


def courbe_mois(vols):
    for annee in sorted(vols["annee"].unique()):
        vols_annee = vols[vols["annee"] == annee]
        moyennes = vols_annee.groupby("mois")["retard_minutes"].mean()
        plt.plot(moyennes.index, moyennes.values, marker="o", label=str(annee))
    plt.xticks(range(1, 13), NOMS_MOIS)
    plt.title("Retard moyen par mois")
    plt.xlabel("Mois")
    plt.ylabel("Retard moyen (minutes)")
    plt.grid(True, linestyle=":")
    plt.legend()


def barres_aeroports(vols, minimum=30):
    nombres = vols.groupby("depart")["retard_minutes"].count()
    moyennes = vols.groupby("depart")["retard_minutes"].mean()
    moyennes = moyennes[nombres >= minimum].sort_values().tail(10)
    barres = plt.barh(moyennes.index, moyennes.values, color="firebrick")
    plt.bar_label(barres, fmt="%.0f", padding=3)
    plt.title("Aéroports de départ les plus en retard")
    plt.xlabel("Retard moyen (minutes)")


def histogramme_retards(vols):
    retards = vols[(vols["retard_minutes"] >= 1) & (vols["retard_minutes"] <= 240)]["retard_minutes"]
    plt.hist(retards, 24, facecolor="firebrick", alpha=0.7)
    plt.title("Répartition des retards de 1 à 240 minutes")
    plt.xlabel("Retard (minutes)")
    plt.ylabel("Nombre de vols")
    plt.grid(True, linestyle=":")


def camembert_ponctualite(vols):
    a_l_heure = len(vols[vols["retard_minutes"] <= 15])
    moyen = len(vols[(vols["retard_minutes"] > 15) & (vols["retard_minutes"] <= 60)])
    grand = len(vols[vols["retard_minutes"] > 60])
    data = [a_l_heure, moyen, grand]
    name = ["À l'heure (15 min max)", "16 à 60 min", "Plus d'1 heure"]
    explode = (0, 0, 0.1)
    plt.pie(data, explode=explode, labels=name, colors=["seagreen", "orange", "firebrick"], autopct="%1.1f%%", startangle=90)
    plt.axis("equal")
    plt.title("Ponctualité des vols")


def barres_pluie(vols):
    noms, moyennes = calculer_moyennes(vols, "pluie", ORDRE_PLUIE)
    barres = plt.bar(noms, moyennes, color="steelblue")
    plt.bar_label(barres, fmt="%.0f", label_type="center", color="white")
    plt.title("Retard moyen selon la pluie au départ")
    plt.ylabel("Retard moyen (minutes)")


def barres_avions(vols, minimum=30):
    nombres = vols.groupby("modele")["retard_minutes"].count()
    moyennes = vols.groupby("modele")["retard_minutes"].mean()
    moyennes = moyennes[nombres >= minimum].sort_values().tail(8)
    barres = plt.barh(moyennes.index, moyennes.values, color="gray")
    plt.bar_label(barres, fmt="%.0f", padding=3)
    plt.title("Retard moyen par modèle d'avion")
    plt.xlabel("Retard moyen (minutes)")


def barres_tranches(vols):
    noms, moyennes = calculer_moyennes(vols, "tranche", ORDRE_TRANCHES)
    barres = plt.bar(noms, moyennes, color="firebrick")
    plt.bar_label(barres, fmt="%.0f", label_type="center", color="white")
    plt.title("Retard moyen selon l'heure de départ")
    plt.ylabel("Retard moyen (minutes)")


def nuage_pluie_retard(mois):
    pluie = mois["pluie_moyenne"].astype(float)
    retard = mois["retard_moyen"].astype(float)
    plt.plot(pluie, retard, "ro")
    plt.title("Pluie et retard, mois par mois")
    plt.xlabel("Pluie moyenne par jour (mm)")
    plt.ylabel("Retard moyen (minutes)")
    plt.grid(True, linestyle=":")


def figure_simple(dessiner, donnees):
    figure = plt.figure(figsize=(8, 4.5))
    dessiner(donnees)
    plt.tight_layout()
    return figure


def tableau_page1(vols):
    figure = plt.figure(1, figsize=(13, 7), layout="constrained")
    plt.subplot(2, 2, 1)
    courbe_mois(vols)
    plt.subplot(2, 2, 2)
    barres_aeroports(vols)
    plt.subplot(2, 2, 3)
    histogramme_retards(vols)
    plt.subplot(2, 2, 4)
    camembert_ponctualite(vols)
    retard_moyen = round(vols["retard_minutes"].mean())
    ponctualite = round(100 - 100 * vols["est_en_retard"].mean())
    plt.suptitle(f"{len(vols)} vols   |   retard moyen : {retard_moyen} min   |   à l'heure : {ponctualite} %", fontsize=16)
    return figure


def tableau_page2(vols, mois):
    figure = plt.figure(2, figsize=(13, 7), layout="constrained")
    plt.subplot(2, 2, 1)
    barres_pluie(vols)
    plt.subplot(2, 2, 2)
    barres_avions(vols)
    plt.subplot(2, 2, 3)
    barres_tranches(vols)
    plt.subplot(2, 2, 4)
    nuage_pluie_retard(mois)
    plt.suptitle("Les causes possibles des retards", fontsize=16)
    return figure