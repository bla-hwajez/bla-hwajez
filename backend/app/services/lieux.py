"""Trouver un lieu (province ou commune) à partir d'un texte libre : « Azilal », « ana f bni mlal »...

Sources : data/ref/provinces.csv (+ alias.csv) et les communes de processed/centres.csv.
Ordre de recherche : nom exact du texte entier, puis groupe de mots exact dans le texte,
puis nom proche (fautes de frappe), toujours en préférant les provinces aux communes.
"""
import difflib
import re
from functools import lru_cache
from typing import Optional

import pandas as pd
from unidecode import unidecode

from app.config import ALIAS_CSV, PROVINCES_CSV
from app.services.centres import get_centres

SEUIL_PROVINCE = 0.8   # nom proche (faute de frappe) : en dessous, ce n'est pas le même nom
SEUIL_COMMUNE = 0.88   # plus strict : 1 500 communes, beaucoup de noms qui se ressemblent

# Débuts de noms très fréquents : seuls, ils ne désignent aucun lieu (« ana f sidi »)
MOTS_GENERIQUES = {"sidi", "oulad", "ouled", "ait", "ain", "had", "beni", "bni", "sebt",
                   "tnine", "jemaa", "souk", "dar", "ras", "el", "al", "moulay", "lalla",
                   "bir", "oued", "tleta", "arbaa", "khemis", "zaouia", "zaouiat", "douar"}

# Écritures courantes en darija / abréviations, en plus de data/ref/alias.csv
ALIAS_DARIJA = {
    "casa": "casablanca", "dar lbida": "casablanca", "dar el beida": "casablanca",
    "bni mlal": "beni mellal", "beni mlal": "beni mellal",
    "mrakch": "marrakech", "marrakesh": "marrakech",
    "fas": "fes", "fez": "fes", "meknas": "meknes",
    "tanja": "tanger assilah", "tangier": "tanger assilah",
    "rbat": "rabat", "lrbt": "rabat", "flrbt": "rabat", "rbt": "rabat",
    "sla": "sale", "temara": "skhirate temara",
    "titwan": "tetouan", "tetuan": "tetouan", "laayoun": "laayoune",
    "oujda": "oujda angad", "agadir": "agadir ida outanane",
    "mohammedia": "mohammedia", "lmohammedia": "mohammedia",
}

# Mots à ignorer quand on cherche un groupe de mots dans une phrase
MOTS_VIDES = {"ana", "f", "fi", "fe", "a", "de", "du", "la", "le", "les", "je", "suis",
              "j", "habite", "nskn", "kansken", "saken", "sakna", "men", "mn", "dyal",
              "ville", "province", "region", "commune", "a", "en", "au", "b", "l"}


def normaliser(s: str) -> str:
    """Même règle que scripts/utils.py : minuscules, sans accents ni ponctuation."""
    return re.sub(r"[^a-z0-9]+", " ", unidecode(str(s)).lower()).strip()


@lru_cache(maxsize=1)
def index_lieux() -> tuple[dict, dict]:
    """Renvoie (provinces, communes) : nom normalisé -> liste de lieux."""
    prov = pd.read_csv(PROVINCES_CSV, encoding="utf-8-sig")
    provinces: dict[str, list[dict]] = {}
    for r in prov.itertuples():
        lieu = {"nom": r.nom, "niveau": "province", "province": r.nom, "region": r.region,
                "latitude": float(r.lat), "longitude": float(r.lon)}
        provinces.setdefault(r.nom_norm, []).append(lieu)

    # alias : variantes d'écriture qui pointent vers une province existante
    alias = pd.read_csv(ALIAS_CSV, encoding="utf-8-sig")
    paires = list(zip(alias["alias"], alias["nom_norm"])) + list(ALIAS_DARIJA.items())
    for a, cible in paires:
        a = normaliser(a)
        if cible in provinces and a not in provinces:
            provinces[a] = provinces[cible]

    # communes : position = moyenne des centres de la commune (une entrée par province)
    df = get_centres()
    df = df[df["precision_gps"] != "province"]  # les 8 ESSP placés au centre de leur province
    communes: dict[str, list[dict]] = {}
    for (commune, province, region), g in df.groupby(["commune", "province", "region"]):
        communes.setdefault(normaliser(commune), []).append({
            "nom": commune, "niveau": "commune", "precision": "commune",
            "province": province, "region": region,
            "latitude": round(float(g["latitude"].mean()), 6),
            "longitude": round(float(g["longitude"].mean()), 6),
        })
    return provinces, communes


def _groupes_de_mots(texte: str) -> list[str]:
    """Tous les groupes de mots consécutifs, les plus longs d'abord (« sidi bennour » avant « sidi »)."""
    mots = texte.split()
    groupes = [" ".join(mots[i:j]) for i in range(len(mots)) for j in range(i + 1, len(mots) + 1)]
    groupes = [g for g in groupes
               if g not in MOTS_VIDES and g not in MOTS_GENERIQUES and len(g) >= 3]
    return sorted(set(groupes), key=lambda g: (-len(g.split()), -len(g)))


def _sans_article(g: str) -> str:
    """« el attaouia » -> « attaouia » : les données écrivent parfois sans l'article (Laattaouia)."""
    mots = g.split()
    while len(mots) > 1 and mots[0] in {"el", "al", "l", "ech", "es", "en"}:
        mots = mots[1:]
    return " ".join(mots)


def chercher_lieu(texte: str) -> dict:
    """Renvoie {"trouve": bool, "lieu": dict|None, "candidats": [...], "methode": str}."""
    provinces, communes = index_lieux()
    q = normaliser(texte)
    vide = {"trouve": False, "lieu": None, "candidats": [], "methode": None, "requete": q}
    if not q:
        return vide

    def position_ville(lieux: list[dict], cle: str) -> list[dict]:
        """Pour une province, on se place sur sa ville du même nom (Azilal -> ville d'Azilal)
        plutôt qu'au centre géographique de la province, qui peut être loin de tout."""
        if len(lieux) != 1 or lieux[0]["niveau"] != "province":
            return lieux
        prov = lieux[0]
        for nom in (cle, normaliser(prov["nom"])):
            ville = [c for c in communes.get(nom, []) if c["province"] == prov["nom"]]
            if ville:
                return [{**prov, "latitude": ville[0]["latitude"], "longitude": ville[0]["longitude"],
                         "precision": "ville"}]
        return [{**prov, "precision": "province"}]

    def resultat(lieux: list[dict], methode: str, cle: str = "") -> dict:
        lieux = position_ville(lieux, cle)
        # Plusieurs communes du même nom dans des provinces différentes : on demande à l'utilisateur
        if len(lieux) > 1:
            return {"trouve": False, "lieu": None, "candidats": lieux, "methode": methode, "requete": q}
        return {"trouve": True, "lieu": lieux[0], "candidats": [], "methode": methode, "requete": q}

    # 1. Le texte entier est un nom connu
    for index in (provinces, communes):
        if q in index:
            return resultat(index[q], "exact", q)

    # 2. Un groupe de mots du texte est un nom connu (« ana f azilal »)
    groupes = _groupes_de_mots(q)

    # 2a. Une province est nommée : on cherche d'abord une commune de CETTE province dans le texte.
    #     « El Attaouia El Kelaâ des Sraghna » = commune d'El Attaouia, province d'El Kelâat Es-Sraghna.
    #     La commune est plus précise que la province, même si son nom est plus court.
    g_prov = next((g for g in groupes if g in provinces), None)
    if g_prov:
        nom_prov = provinces[g_prov][0]["province"]
        # on ignore les groupes qui font partie du nom de la province lui-même
        reste = [g for g in groupes if g not in g_prov and g_prov not in g]
        trouvees, methode, cle, score = [], None, "", None
        for g in reste:                                    # nom exact
            if g in communes:
                trouvees, methode, cle = communes[g], "dans_le_texte", g
                break
        if not trouvees:                                   # nom approché (« el attaouia » ~ « laattaouia »)
            for g in reste:
                variantes = {g, _sans_article(g)}
                for v in variantes:
                    if len(v) < 5 or v in MOTS_GENERIQUES:
                        continue
                    for nom in difflib.get_close_matches(v, communes.keys(), n=1, cutoff=SEUIL_COMMUNE):
                        sc = difflib.SequenceMatcher(None, v, nom).ratio()
                        if score is None or sc > score:
                            trouvees, methode, cle, score = communes[nom], "approche", nom, round(sc, 2)
        dans_la_province = [c for c in trouvees if c["province"] == nom_prov]
        if dans_la_province:
            r = resultat(dans_la_province, methode, cle)
            if score is not None:
                r["score"] = score
            return r
        return resultat(provinces[g_prov], "dans_le_texte", g_prov)

    # 2b. Pas de province : un nom de commune exact dans le texte
    for g in groupes:
        if g in communes:
            return resultat(communes[g], "dans_le_texte", g)

    # 3. Nom proche (faute de frappe) : provinces d'abord, puis communes
    candidats_flous = [g for g in [q] + groupes if len(g) >= 5 and g not in MOTS_GENERIQUES]
    for index, seuil in ((provinces, SEUIL_PROVINCE), (communes, SEUIL_COMMUNE)):
        meilleur, score = None, 0.0
        for g in candidats_flous:
            for nom in difflib.get_close_matches(g, index.keys(), n=1, cutoff=seuil):
                s = difflib.SequenceMatcher(None, g, nom).ratio()
                if s > score:
                    meilleur, score = nom, s
        if meilleur:
            r = resultat(index[meilleur], "approche", meilleur)
            r["score"] = round(score, 2)
            return r

    return vide
