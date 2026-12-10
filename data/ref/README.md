# Données de référence : régions et provinces du Maroc

Source : OpenStreetMap (c) les contributeurs OpenStreetMap, licence ODbL.
Découpage actuel : 12 régions, 75 provinces et préfectures.

## Fichiers
- regions.csv / regions.geojson : 12 régions
- provinces.csv / provinces.geojson : 75 provinces et préfectures
- alias.csv : variantes d'écriture vers le nom officiel (colonne nom_norm)

## Colonnes principales
- nom : nom officiel en français
- nom_norm : nom sans accents ni ponctuation, à utiliser pour joindre les fichiers
- region, region_norm (provinces) : région de rattachement
- type (provinces) : province ou prefecture
- lat, lon : point représentatif de la zone

## Outils (dossier scripts)
- scripts/utils.py : normalize(nom), nom sans accents ni ponctuation pour les jointures
- scripts/geocode_coaph.py : localiser(lieu, province), nom de lieu vers latitude/longitude (1 seconde par lieu)
