# Bla Hwajez : site public et tableau de bord

**Bla Hwajez** (بلا حواجز, « l'accès aux droits, sans barrières ») aide les personnes en situation de
handicap au Maroc et leurs aidants à trouver un centre (COAPH, centre de santé, hôpital) et à comprendre
leurs démarches, par un assistant WhatsApp en darija. Ce dossier contient le **site public** qui présente
l'offre de services et le **tableau de bord** destiné aux décideurs.

Projet réalisé pour le Hackathon Open Data, 3e édition (ADD x ENSIAS x inwi), ENSIAS, Rabat.

## Les pages du site

| Page | Contenu |
|---|---|
| Accueil | Le problème, les chiffres clés et le fonctionnement du projet |
| Carte des centres | Carte des COAPH, des établissements de soins de santé primaires et des hôpitaux, avec filtres |
| Tableau de bord | Priorité de l'offre par région, croisée avec les demandes reçues par le bot |
| Sources et méthode | Origine, date et licence de chaque jeu de données, méthode du score, limites |

## Lancer le site en local

Il faut Python 3.10 ou plus récent. Les commandes sont à lancer depuis la racine du dépôt.

```bash
python3 -m venv .venv
source .venv/bin/activate              # Windows : .venv\Scripts\activate
pip install -r requirements.txt        # le bot
pip install -r dashboard/requirements.txt   # le site
```

La page « Tableau de bord » affiche le tableau fourni par le bot : **il faut lancer les deux**, dans deux
terminaux.

```bash
# Terminal 1 : le bot (simulateur http://127.0.0.1:8000/, tableau http://127.0.0.1:8000/tableau)
bash run.sh                            # Windows : .\run.ps1

# Terminal 2 : le site (à lancer depuis dashboard/, pour que le thème soit chargé)
cd dashboard
streamlit run Accueil.py
```

Sans le bot, la page « Tableau de bord » affiche un message qui explique comment le lancer. Le bot lit sa
clé Gemini dans un fichier `.env` à la racine (voir le README principal). Ce fichier n'est jamais envoyé
sur GitHub.

### Données de démonstration

Pour remplir le tableau de bord avant d'avoir de vraies demandes :

```bash
python tableau_de_bord/demo.py --vider   # supprime les lignes de démonstration puis en ajoute
```

Ces demandes sont **simulées**, à partir des effectifs du HCP et des vraies distances aux centres. Le tableau
les signale par un bandeau et par l'étiquette « Données simulées ». La liste déroulante en haut du tableau
permet d'afficher seulement les demandes réelles.

## Confidentialité

- Le journal du bot (`tableau_de_bord/journal.db`) garde **une ligne par message**, sans numéro de
  téléphone, sans nom et sans texte. Il n'est pas versionné.
- Tout nombre **inférieur à 5** est masqué dans le tableau de bord, pour que personne ne soit
  reconnaissable (loi 09-08).

## Score de priorité de l'offre

Le score compare les **12 régions entre elles**, de 0 à 100. Il combine :

- **62,5 %** : le nombre estimé de personnes en situation de handicap par COAPH ;
- **37,5 %** : la prévalence du handicap en milieu rural.

C'est un indicateur exploratoire. La part des 60 ans et plus n'est pas incluse, faute de données
régionales. Les effectifs régionaux sont des estimations : seul le total national du HCP (1 734 766
personnes) est un dénombrement, et la somme des estimations le dépasse de 1,1 %. Une région qui compte très
peu de COAPH obtient mécaniquement un ratio très élevé : à lire avec prudence. Un score élevé signale que
les besoins estimés pèsent le plus par rapport à l'offre recensée, et non un jugement sur la qualité des
services.

## Sources et licences

| Données | Source | Licence |
|---|---|---|
| Liste des COAPH (mise à jour le 12 août 2024) | Ministère de la Solidarité, de l'Insertion sociale et de la Famille, via data.gov.ma | ODbL |
| Établissements de soins de santé primaires 2025 | Ministère de la Santé et de la Protection sociale, via data.gov.ma | ODbL |
| Hôpitaux 2025 | Ministère de la Santé et de la Protection sociale, via data.gov.ma | ODbL |
| Limites des régions et des provinces, géocodage | © les contributeurs d'OpenStreetMap | ODbL |
| Personnes en situation de handicap (RGPH 2024) | Haut-Commissariat au Plan (HCP), avec l'UNFPA | Données publiques : citer le HCP |
| Fonds de carte | Esri, HERE, Garmin, © les contributeurs d'OpenStreetMap | Voir les conditions des fournisseurs |

Le détail (dates de consultation, liens, traitements) figure dans `sources.csv` à la racine du dépôt et
dans la page « Sources et méthode » du site.

## Limites connues

- Les listes de centres reflètent les données ouvertes disponibles : un centre absent de data.gov.ma
  n'apparaît pas.
- Les demandes de démonstration ne sont pas de vraies demandes : elles servent à montrer ce que le tableau
  donnera quand le bot sera utilisé.
- La page « Tableau de bord » dépend du bot : le site ne peut pas, tel quel, être hébergé seul sur un
  service en ligne sans héberger aussi le bot.

## Organisation du dossier

```
dashboard/
  Accueil.py                     page d'accueil
  pages/
    1_Carte_des_centres.py       carte et filtres
    2_Tableau_de_bord.py         affiche le tableau du bot dans le site
    9_Sources_et_méthode.py      sources, méthode, limites
  components/                    style, blocs de page, cartes, chargement des données
  .streamlit/config.toml         thème (couleurs)
tableau_de_bord/
  index.html                     le tableau de bord (servi par le bot sur /tableau)
  journal.py                     journal anonyme et indicateurs
  demo.py                        données de démonstration
```
