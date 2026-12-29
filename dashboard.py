import os
import matplotlib.pyplot as plt
from analyse.graphiques import tableau_page1, tableau_page2
from config import lire_sql

vols = lire_sql("SELECT * FROM vue_vols")
mois = lire_sql("SELECT * FROM vue_mois")
os.makedirs("images", exist_ok=True)
page1 = tableau_page1(vols)
page1.savefig("images/tableau_page1.png", dpi=150)
page2 = tableau_page2(vols, mois)
page2.savefig("images/tableau_page2.png", dpi=150)
plt.show()