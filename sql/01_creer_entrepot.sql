drop schema if exists dw CASCADE;

create schema dw;
set search_path to dw;

create table dim_date (
   id_date integer primary key,
   date_complete date not null,
   jour integer not null,
   nom_jour varchar(10) not null,
   mois integer not null,
   nom_mois varchar(10) not null,
   trimestre integer not null,
   annee integer not null,
   saison varchar(10) not null,
   type_jour varchar(10) not null
   );

create table dim_aeroport (
   id_aeroport integer primary key,
   code_iata varchar(3) not null unique,
   nom varchar(150) not null,
   ville varchar(100) not null,
   pays varchar(100) not null
  );

create table dim_avion(
    id_avion integer primary key,
	code_avion varchar(20) not null unique,
	modele varchar(20) not null 
  );

create table dim_heure (
    id_heure integer primary key ,
	heure integer not null unique,
	tranche varchar(20) not null
  );

create table dim_meteo (
    id_meteo integer primary key,
	pluie varchar(20) not null,
	vent varchar(20) not null,
	unique(pluie, vent)
  );

create table fait_vol (
    id_vol varchar(30) primary key,
	id_date integer not null references dim_date,
    id_heure integer not null references dim_heure,
	id_aeroport_depart integer not null references dim_aeroport,
	id_aeroport_arrivee integer not null references dim_aeroport,
	id_avion integer not null references dim_avion,
	id_meteo integer not null references dim_meteo,
	retard_minutes integer not null,
	duree_prevue integer not null,
	est_en_retard integer not null
   );

create table fait_meteo_jour (
    id_date integer not null references dim_date,
	id_aeroport integer not null references dim_aeroport,
	pluie_mm numeric(6,1) not null,
	vent_kmh numeric(6,1) not null,
	primary key (id_date, id_aeroport)
    );

create index idx_fait_heure on fait_vol (id_heure);
create index idx_fait_date on fait_vol(id_heure);
create index idx_fait_depart on fait_vol(id_aeroport_depart);
create index idx_fait_arrivee on fait_vol(id_aeroport_arrivee);
create index idx_fait_avion on fait_vol(id_meteo);

create view vue_vols as
select f.id_vol, d.date_complete, d.annee, d.trimestre, d.mois, d.nom_mois,
d.nom_jour, d.saison, d.type_jour, h.heure, h.tranche,
dep.code_iata || '-' || dep.ville as depart, dep.pays as pays_depart,
arr.code_iata || '-' || dep.ville as arrivee, arr.pays as pays_arrivee,
a.modele, m.pluie, m.vent,
f.retard_minutes, f.duree_prevue, f.est_en_retard
from fait_vol f 
join dim_date d on d.id_date = f.id_date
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

	  
    


   
