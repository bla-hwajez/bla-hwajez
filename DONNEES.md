# Données du projet Bla Hwajez

Branche `data`. Bibliothèques : pandas, geopandas, openpyxl, unidecode, geopy.

## Fichiers à utiliser

| Fichier | Pour qui | Contenu |
|---|---|---|
| `processed/centres.csv` | backend, frontend | 3 512 centres : 80 COAPH, 3 248 ESSP, 184 hôpitaux |
| `processed/centres.geojson` | frontend (carte) | les mêmes centres en points |
| `Roger_Data/processed/priorite_territoriale_region.csv` | frontend (tableau de bord) | une ligne par région : population, effectif estimé, centres, score de priorité |
| `Roger_Data/processed/indicateurs_preliminaires_region.csv` | frontend (tableau de bord) | prévalences par milieu et par sexe (HCP, Tableau 7) |
| `data/ref/regions.geojson`, `data/ref/provinces.geojson` | frontend (carte) | limites des régions et provinces |
| `kb/fiches/*.md`, `kb/liens.csv` | ai-engine (RAG) | fiches droits et démarches, liens officiels et COAPH |
| `processed/chiffres_pitch.md` | pitch | chiffres HCP avec leur page |

Les noms de régions de Roger s'écrivent sans tréma (« Al Hoceima ») : pour les relier aux cartes, utiliser `normalize()` de `scripts/utils.py` des deux côtés.

## Mise à jour

Depuis la racine du dépôt, dans cet ordre :

```
python scripts/coaph_pipeline.py                  # COAPH (Hasnae)
python scripts/script_essp.py                     # ESSP (Ihab)
python scripts/geocode_essp.py                    # ESSP : contrôle des positions
python Roger_Data/scripts/clean_hopitaux.py       # hôpitaux (Roger)
python Roger_Data/scripts/analyse_hopitaux.py
python Roger_Data/scripts/extraction_rgph.py
python Roger_Data/scripts/estimation_effectifs_regionaux.py
python Roger_Data/scripts/fusion_preliminaire.py
python Roger_Data/scripts/calcul_score_priorite.py
python scripts/03_centres.py                      # fichier commun des centres
python scripts/generer_liens.py                   # liens du bot
python scripts/verifier_kb.py                     # contrôle des fiches
```

`coaph_pipeline.py` et `script_essp.py` interrogent OpenStreetMap (une requête par seconde) : à relancer seulement si la source change.

## processed/centres.csv

| Colonne | Description |
|---|---|
| `id` | `COAPH_001`…, `ESSP_0001`…, `HOP_001`… |
| `type` | `coaph`, `essp` ou `hopital` |
| `nom` | nom du centre |
| `categorie` | `COAPH`, ou code de la source (ESSP : CSU-1, CSR-1, DR…, hôpitaux : HP, HPr, HR…) |
| `region`, `province` | noms officiels de `data/ref/` (les préfectures de Casablanca sont regroupées sous Casablanca) |
| `commune` | commune (ESSP, hôpitaux) ou ville du centre (COAPH) |
| `adresse` | adresse en arabe (COAPH seulement) |
| `telephone` | COAPH seulement ; 3 numéros sont partagés par deux centres, 1 est absent de la source |
| `latitude`, `longitude` | position WGS84 |
| `precision_gps` | `ville` (COAPH), `commune` (ESSP, hôpitaux) ou `province` (point de référence de la province) |
| `source` | jeu de données d'origine |

Lecture avec pandas : `pd.read_csv("processed/centres.csv", dtype={"telephone": str})`, pour garder le 0 des numéros.

## Méthode

- Noms de provinces : rapprochés des tables `data/ref/` avec `alias.csv`.
- Positions ESSP : `geocode_essp.py` vérifie que chaque commune tombe dans sa province. Sinon, il relance la recherche dans le rectangle de la province ; sans résultat, la commune prend le point de la province (`Precision = province`).
- Hôpitaux : position de leur commune, reprise du fichier ESSP.
- Effectif estimé : population × prévalence du Tableau 7 ; le total dépasse de 1,1 % les 1 734 766 personnes du HCP (taux arrondis, population légale).
- Exception connue : la source rattache le COAPH de Martil à la province de Tétouan, alors que Martil est dans la préfecture de M'diq-Fnideq. Le rattachement de la source est conservé.

## Licences

COAPH, ESSP, hôpitaux : data.gov.ma, licence ODbL. Limites administratives et géocodage : © les contributeurs d'OpenStreetMap, ODbL. Chiffres HCP : citer la source HCP. Le détail par fichier est dans `sources.csv`.
