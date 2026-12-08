
# Source et traitement des données COAPH

## Source

- **Jeu de données** : Liste des centres d'Orientation et d'Assistance des Personnes en Situation de Handicap (COAPH)
- **Publié par** : Ministère de la Solidarité (data.gov.ma)
- **Page du jeu de données** : https://data.gov.ma/data/fr/dataset/liste-des-centres-d-orientation-et-d-assistance-des-personnes-en-situation-de-handicap-coaph
- **Ressource téléchargée** : https://data.gov.ma/data/fr/dataset/liste-des-centres-d-orientation-et-d-assistance-des-personnes-en-situation-de-handicap-coaph/resource/c7edf103-e035-4a33-8957-ea4da820f474
- **Date de mise à jour (page)** : 19 août 2024
- **Date de téléchargement** : 07/12/2026
- **Traité par** : Hasnae SEBBAR

## Fichier brut

| Nom d'origine | Nom dans le projet                       | Contenu                                                               |
| ------------- | ---------------------------------------- | --------------------------------------------------------------------- |
| _.xlsx        | `data/raw/coaph_liste_2024-08-19.xlsx` | 80 centres COAPH : téléphone, adresse, province, région (en arabe) |

## Traitements effectués

Script : `data/scripts/coaph_pipeline.py`. Résultats : `data/processed/coaph_final.csv` et `data/processed/coaph.geojson`.

1. Nettoyage des espaces et harmonisation des noms de régions (tirets).
2. Téléphones : conservation des chiffres uniquement.
3. **8 provinces manquantes complétées** à partir de l'adresse : El Brouj et Ben Ahmed (Settat), Taroudant, Zag (Assa-Zag), Smara, Laâyoune, Béni Mellal, Khénifra.
4. Ajout des noms français des régions et des provinces.
5. Géolocalisation au niveau de la ville avec OpenStreetMap (Nominatim) : colonnes `Latitude` et `Longitude`.

## Colonnes du fichier final

`region_ar`, `region_fr`, `province_ar`, `province_fr`, `adresse_ar`, `telephone`, `Latitude`, `Longitude`

## Limites connues

- Les coordonnées correspondent au **centre de la ville**, pas à l'adresse exacte du centre.
- 1 téléphone manquant dans la source (centre de Khénifra, Hay Fellahi).
- 3 numéros de téléphone sont partagés par deux centres différents dans la source (non modifiés).
- Deux paires de centres ont les mêmes coordonnées (Es-Semara et Laâyoune).
- Certaines « provinces » du fichier source sont des arrondissements de Casablanca (Anfa, Aïn Chock, Ben M'Sick, etc.).
