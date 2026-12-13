# Données

## Quel fichier utiliser

- Backend : `processed/centres.csv` (80 COAPH, 3 248 ESSP, 184 hôpitaux)
- Carte : `processed/centres.geojson`, `data/ref/regions.geojson`, `data/ref/provinces.geojson`
- Tableau de bord : `Roger_Data/processed/priorite_territoriale_region.csv` et `indicateurs_preliminaires_region.csv` (prévalences par milieu et par sexe)
- RAG : `kb/fiches/` (source, en français), `kb/darija/` (même contenu en darija, envoyé au modèle) et `kb/liens.csv`
- Pitch : `processed/chiffres_pitch.md`

Dans ces fichiers, les noms de régions et de provinces sont ceux de `data/ref/`. Les fichiers intermédiaires gardent l'écriture de leur source.

## Colonnes de centres.csv

- `id` : COAPH_001, ESSP_0001, HOP_001...
- `type` : coaph, essp ou hopital
- `nom`, `categorie` (codes de la source : CSU-1, CSR-1, DR, HP, HPr...)
- `region`, `province` : noms de `data/ref/`. Les préfectures de Casablanca sont regroupées sous Casablanca.
- `commune` : commune pour les ESSP et les hôpitaux, ville pour les COAPH
- `adresse`, `telephone` : COAPH seulement
- `latitude`, `longitude`
- `precision_gps` : ville, commune ou province (8 ESSP introuvables sur OpenStreetMap, placés au centre de leur province)
- `source`

Pour garder le 0 des numéros : `pd.read_csv("processed/centres.csv", dtype={"telephone": str})`

## Mettre à jour

Depuis la racine du dépôt :

```
python scripts/coaph_pipeline.py
python scripts/script_essp.py
python scripts/geocode_essp.py
python Roger_Data/scripts/clean_hopitaux.py
python Roger_Data/scripts/analyse_hopitaux.py
python Roger_Data/scripts/extraction_rgph.py
python Roger_Data/scripts/estimation_effectifs_regionaux.py
python Roger_Data/scripts/fusion_preliminaire.py
python Roger_Data/scripts/calcul_score_priorite.py
python scripts/03_centres.py
python scripts/generer_liens.py
python scripts/verifier_kb.py
```

`coaph_pipeline.py` et `script_essp.py` refont tout le géocodage (une requête par seconde), à relancer seulement si la source change.

Bibliothèques : pandas, geopandas, openpyxl, unidecode, geopy.

## À savoir

- Les COAPH sont placés au niveau de la ville, les ESSP et les hôpitaux au niveau de la commune.
- `geocode_essp.py` vérifie que chaque commune tombe dans sa province et relance la recherche sinon.
- La source rattache le COAPH de Martil à Tétouan (Martil est dans la préfecture de M'diq-Fnideq) : on garde la source.
- L'effectif estimé par région (population × prévalence) dépasse de 1,1 % le total HCP de 1 734 766.
- Licences : data.gov.ma et OpenStreetMap en ODbL, chiffres HCP à citer. Détail dans `sources.csv`.
