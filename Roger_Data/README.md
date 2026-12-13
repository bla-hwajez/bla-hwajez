# Analyse territoriale du handicap et des infrastructures hospitalières – Bla Hwajez

## 1. Présentation

Cette partie du projet Bla Hwajez consiste à exploiter les données relatives aux établissements hospitaliers et au handicap au Maroc afin de produire des indicateurs territoriaux à l'échelle des 12 régions.

Les objectifs sont :
- Recenser les établissements hospitaliers par région et province.
- Exploiter les statistiques du RGPH 2024 relatives au handicap.
- Estimer les effectifs régionaux de personnes en situation de handicap (PSH).
- Construire un indicateur exploratoire de priorité territoriale.
- Produire des données structurées exploitables dans le projet.

## 2. Sources des données

### 2.1. Données hospitalières

Source : liste des établissements hospitaliers 2025.

Fichier source : `raw/liste-des-hopitaux-2025.xlsx`

Le fichier contient 184 établissements et les informations suivantes :
- Région
- Province ou délégation
- Commune
- Nom de l'établissement
- Catégorie

### 2.2. Données RGPH 2024

Source : Haut-Commissariat au Plan (HCP), RGPH 2024.

Fichier source : `raw/rgph_handicap_2024.pdf`

Les données exploitées comprennent :
- Tableau 6 : effectifs nationaux des personnes en situation de handicap.
- Tableau 7 : prévalence du handicap par région, milieu de résidence et sexe.

Le rapport ne fournit pas les effectifs officiels de PSH par région ou province.

### 2.3. Population légale 2024

Source : HCP, RGPH 2024.

Fichier source : `raw/population_rgph_2024.xlsx`

Ces données permettent de récupérer la population totale de chacune des 12 régions.

## 3. Traitement des données

### 3.1. Nettoyage des données hospitalières

Le script `clean_hopitaux.py` permet de :
- Uniformiser les noms des colonnes.
- Nettoyer les espaces.
- Harmoniser les données textuelles.
- Générer un fichier CSV propre.

Résultat : 184 établissements conservés.

### 3.2. Analyse des établissements hospitaliers

Le script `analyse_hopitaux.py` produit trois fichiers :
- `hopitaux_par_region.csv`
- `hopitaux_par_province.csv`
- `hopitaux_par_categorie_region.csv`

Ces fichiers permettent d'étudier la répartition des établissements selon leur localisation et leur catégorie.

### 3.3. Extraction des données RGPH

Le script `extraction_rgph.py` extrait les taux de prévalence régionaux.

Le script `extraction_effectifs_rgph.py` extrait les effectifs nationaux de PSH.

Fichiers générés :
- `rgph_prevalence_region.csv`
- `rgph_effectifs_nationaux.csv`

### 3.4. Estimation des effectifs régionaux de PSH

Le HCP fournit les taux de prévalence régionaux, mais pas les effectifs régionaux officiels.

Une estimation a donc été réalisée selon la formule :

Effectif estimé de PSH = Population régionale × Taux de prévalence / 100

Le calcul utilise :
- La population légale régionale du RGPH 2024.
- Le taux de prévalence régional du Tableau 7 du RGPH 2024.

Le script utilisé est `estimation_effectifs_regionaux.py`.

Résultat : `effectifs_estimes_handicap_region.csv`.

**Important :** ces valeurs sont des estimations calculées à partir des taux de prévalence publiés, et non des effectifs régionaux officiels du HCP.

### 3.5. Fusion des indicateurs

Le script `fusion_preliminaire.py` combine :
- Le nombre d'hôpitaux par région.
- Les taux de prévalence du handicap.
- Les populations régionales.
- Les effectifs estimés de PSH.

Les correspondances entre les noms des régions ont été harmonisées.

Résultat : 12 régions correctement fusionnées dans `indicateurs_preliminaires_region.csv`.

## 4. Indicateur de priorité territoriale

Un score exploratoire sur 100 a été construit afin de comparer les régions selon trois dimensions :

| Dimension | Pondération |
|---|---:|
| Effectif estimé de PSH | 40 % |
| Prévalence du handicap | 30 % |
| Déficit de disponibilité hospitalière | 30 % |

### 4.1. Densité hospitalière

Densité hospitalière = (Nombre d'hôpitaux / Population régionale) × 100 000

### 4.2. Normalisation

Les indicateurs sont normalisés entre 0 et 100 selon la méthode Min-Max.

Pour la densité hospitalière, la normalisation est inversée afin qu'une densité plus faible corresponde à un déficit plus important.

### 4.3. Formule du score

Score de priorité = (0,40 × Score de charge) + (0,30 × Score de prévalence) + (0,30 × Score de déficit hospitalier)

### 4.4. Classification

| Score | Niveau de priorité |
|---|---|
| Score ≥ 66 | Priorité élevée |
| 33 ≤ Score < 66 | Priorité moyenne |
| Score < 33 | Priorité faible |

### 4.5. Résultats obtenus

Le classement produit est le suivant :

| Rang | Région | Score | Niveau |
|---:|---|---:|---|
| 1 | Fès-Meknès | 87,63 | Élevée |
| 2 | Casablanca-Settat | 85,41 | Élevée |
| 3 | Marrakech-Safi | 78,33 | Élevée |
| 4 | Rabat-Salé-Kénitra | 74,54 | Élevée |
| 5 | Tanger-Tétouan-Al Hoceima | 69,23 | Élevée |
| 6 | Béni Mellal-Khénifra | 66,83 | Élevée |
| 7 | Souss-Massa | 63,11 | Moyenne |
| 8 | Oriental | 60,88 | Moyenne |
| 9 | Drâa-Tafilalet | 49,25 | Moyenne |
| 10 | Guelmim-Oued Noun | 28,11 | Faible |
| 11 | Dakhla-Oued Ed-Dahab | 26,83 | Faible |
| 12 | Laâyoune-Sakia El Hamra | 7,61 | Faible |

Répartition :
- 6 régions à priorité élevée.
- 3 régions à priorité moyenne.
- 3 régions à priorité faible.

Le script utilisé est `calcul_score_priorite.py`.

## 5. Visualisation

Le script `visualiser_priorites.py` génère deux graphiques :
- `classement_priorites.png` : classement des régions selon leur score.
- `effectifs_estimes_psh.png` : répartition estimée des PSH par région.

## 6. Organisation des fichiers

```text
Roger_Data/
│
├── raw/
│   ├── liste-des-hopitaux-2025.xlsx
│   ├── rgph_handicap_2024.pdf
│   └── population_rgph_2024.xlsx
│
├── processed/
│   ├── hopitaux_2025_clean.csv
│   ├── hopitaux_par_categorie_region.csv
│   ├── hopitaux_par_province.csv
│   ├── hopitaux_par_region.csv
│   ├── rgph_prevalence_region.csv
│   ├── rgph_effectifs_nationaux.csv
│   ├── effectifs_estimes_handicap_region.csv
│   ├── indicateurs_preliminaires_region.csv
│   └── priorite_territoriale_region.csv
│
├── scripts/
│   ├── exploration_hopitaux.py
│   ├── clean_hopitaux.py
│   ├── analyse_hopitaux.py
│   ├── extraction_rgph.py
│   ├── extraction_effectifs_rgph.py
│   ├── estimation_effectifs_regionaux.py
│   ├── fusion_preliminaire.py
│   ├── calcul_score_priorite.py
│   └── visualiser_priorites.py
│
├── visualisations/
│   ├── classement_priorites.png
│   └── effectifs_estimes_psh.png
│
└── README.md
```

## 7. Limites méthodologiques

Plusieurs limites doivent être prises en compte :

- Les effectifs régionaux de PSH sont estimés et ne constituent pas des chiffres officiels publiés par le HCP.
- Les données hospitalières recensent les établissements, mais ne renseignent pas sur leur capacité d'accueil, leurs équipements ou leur accessibilité physique.
- Le nombre d'hôpitaux rapporté à la population constitue un indicateur simplifié de disponibilité hospitalière.
- Les pondérations et les seuils du score sont des choix méthodologiques exploratoires.
- Les résultats ne doivent pas être interprétés comme une mesure directe de l'accessibilité des services de santé.

## 8. Conclusion

Cette contribution fournit une base de données territoriale structurée permettant de rapprocher les statistiques du handicap et la répartition des établissements hospitaliers au Maroc.

Les indicateurs produits pourront être enrichis ultérieurement par les données géographiques, les coordonnées des établissements et les informations relatives à l'accessibilité des infrastructures.

Cette base constitue une première étape pour identifier les territoires nécessitant une attention particulière dans le cadre du projet Bla Hwajez.