"""Journal anonyme des demandes : une ligne par message, sans numéro, sans nom, sans texte.

Le thème, le blocage et la mention d'un enfant viennent de l'analyse d'intention
(transcription/comprehension_vocal.py), sans appel Gemini de plus.

Les indicateurs du tableau de bord sont calculés à partir de ce journal. Un nombre inférieur
à SEUIL n'est pas affiché, pour qu'on ne puisse reconnaître personne (loi 09-08).
"""
import csv
import math
import os
import sqlite3
from datetime import date
from functools import lru_cache
from pathlib import Path

from recherche import BASE, normaliser, scores

FICHIER = Path(os.environ.get("JOURNAL_DB", Path(__file__).resolve().parent / "journal.db"))
SEUIL = 5
BLOCAGES = {"refus", "papier_manquant", "attente", "distance", "autre"}
STATUTS_CENTRE = {"centres_trouves", "lieu_inconnu", "lieu_ambigu", "aucun_centre"}

COLONNES = {
    "date": "TEXT", "source": "TEXT", "canal": "TEXT", "intention": "TEXT", "service": "TEXT",
    "statut": "TEXT", "region": "TEXT", "province": "TEXT", "distance_km": "REAL",
    "couvert": "INTEGER", "blocage": "TEXT", "enfant": "INTEGER", "theme": "TEXT", "secours": "INTEGER",
}


def charger_regions() -> dict:
    with open(BASE / "data" / "ref" / "provinces.csv", encoding="utf-8-sig") as f:
        return {normaliser(l["nom"]): (l["nom"], l["region"]) for l in csv.DictReader(f)}


PROVINCES = charger_regions()


def situer(province: str) -> tuple:
    """(province, région) avec les noms de data/ref, ou (None, None)."""
    return PROVINCES.get(normaliser(province or ""), (None, None))


# Besoins pour lesquels aucun centre ni aucune démarche officielle ne répond : même si le bot
# renvoie un COAPH, la demande est comptée comme "non couverte" (matrice "Quels services manquent").
BESOINS_SANS_SERVICE = ("transport", "taxi", "emploi", "travail", "logement", "domicile", "medicament")


def besoin_sans_service(resultat: dict) -> bool:
    theme = normaliser(resultat.get("theme") or "")
    return resultat.get("blocage") != "distance" and any(m in theme for m in BESOINS_SANS_SERVICE)


def ligne(canal: str, resultat: dict, reponse: dict, texte: str = None, droits: dict = None,
          source: str = "reel") -> dict:
    """Ce qu'on garde d'un message. Le texte sert seulement à savoir si une fiche du RAG répond."""
    statut = reponse.get("statut")
    centres = reponse.get("centres") or []
    lieu = reponse.get("lieu") or {}
    intention = resultat.get("intention") or ("trouver_centre" if statut in STATUTS_CENTRE else "autre")
    province, region = situer(lieu.get("province") or resultat.get("province")
                              or (centres[0]["province"] if centres else None))

    if intention == "droits_demarches":
        couvert = int(bool(scores(texte or "")))
        service = droits["fiches"][0] if droits else "droits"
    elif intention == "trouver_centre":
        couvert = {"centres_trouves": 1, "aucun_centre": 0}.get(statut)
        service = "centre_" + (centres[0]["type"] if centres else resultat.get("type_centre") or "coaph")
        if besoin_sans_service(resultat):
            couvert = 0
    else:
        couvert = 0 if intention == "autre" else None
        service = intention

    blocage = resultat.get("blocage")
    return {
        "date": date.today().isoformat(), "source": source, "canal": canal, "intention": intention,
        "service": service, "statut": statut, "region": region, "province": province,
        "distance_km": centres[0].get("distance_km") if centres else None,
        "couvert": couvert, "blocage": blocage if blocage in BLOCAGES else None,
        "enfant": int(resultat.get("enfant") is True),
        "theme": (resultat.get("theme") or "").strip().lower()[:60] or None,
        "secours": int(bool(droits and droits.get("secours"))),
    }


def connecter() -> sqlite3.Connection:
    db = sqlite3.connect(FICHIER)
    db.row_factory = sqlite3.Row
    db.execute(f"CREATE TABLE IF NOT EXISTS demandes ({', '.join(f'{c} {t}' for c, t in COLONNES.items())})")
    return db


def enregistrer(lignes) -> None:
    lignes = [lignes] if isinstance(lignes, dict) else lignes
    with connecter() as db:
        db.executemany(f"INSERT INTO demandes ({', '.join(COLONNES)}) VALUES ({', '.join('?' * len(COLONNES))})",
                       [[l.get(c) for c in COLONNES] for l in lignes])


def masquer(n):
    return n if n is None or n >= SEUIL else None


def taux(n, total):
    return round(100 * n / total, 1) if n is not None and total and total >= SEUIL else None


def effectifs_regions() -> dict:
    """Personnes en situation de handicap et score de priorité de l'offre, par région (Roger_Data)."""
    with open(BASE / "Roger_Data" / "processed" / "priorite_territoriale_region.csv", encoding="utf-8-sig") as f:
        return {l["region"]: (int(l["effectif_estime_handicap"]), float(l["score_priorite"]))
                for l in csv.DictReader(f)}


def distance_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


@lru_cache(maxsize=1)
def offre_provinces() -> tuple:
    """COAPH de chaque province et distance moyenne au COAPH le plus proche (données réelles).

    La distance part des centres de santé (ESSP) de la province, là où vivent les habitants,
    ou du centre de la province s'il n'y en a pas.
    """
    with open(BASE / "processed" / "centres.csv", encoding="utf-8-sig") as f:
        centres = list(csv.DictReader(f))
    with open(BASE / "data" / "ref" / "provinces.csv", encoding="utf-8-sig") as f:
        provinces = list(csv.DictReader(f))
    coaph = [(float(c["latitude"]), float(c["longitude"])) for c in centres if c["type"] == "coaph"]

    def acces(lat, lon):
        return min(distance_km(lat, lon, *c) for c in coaph)

    offre = []
    for p in provinces:
        points = [(float(c["latitude"]), float(c["longitude"])) for c in centres
                  if c["type"] == "essp" and c["province"] == p["nom"]] or [(float(p["lat"]), float(p["lon"]))]
        offre.append({"province": p["nom"], "region": p["region"],
                      "nombre_coaph": sum(c["type"] == "coaph" and c["province"] == p["nom"] for c in centres),
                      "distance_coaph_km": round(sum(acces(*pt) for pt in points) / len(points), 1)})
    return tuple(offre)


def indicateurs(source: str = "tout") -> dict:
    with connecter() as db:
        def requete(sql, condition=None):
            conditions = (["source = ?"] if source != "tout" else []) + ([condition] if condition else [])
            where = "WHERE " + " AND ".join(conditions) if conditions else ""
            return [dict(r) for r in db.execute(sql.format(where=where), [source] if source != "tout" else [])]

        total = requete("SELECT COUNT(*) AS n FROM demandes {where}")[0]["n"]
        services = requete("""SELECT service, COUNT(*) AS demandes, SUM(blocage IS NOT NULL) AS blocages,
                              SUM(enfant) AS enfants FROM demandes {where}
                              GROUP BY service ORDER BY demandes DESC""")
        regions = requete("""SELECT region, COUNT(*) AS demandes, SUM(blocage IS NOT NULL) AS blocages,
                             SUM(enfant) AS enfants, SUM(couvert = 0) AS non_couverts,
                             SUM(distance_km > 20) AS loin, AVG(distance_km) AS distance_moyenne_km
                             FROM demandes {where} GROUP BY region ORDER BY demandes DESC""", "region IS NOT NULL")
        non_couverts = requete("""SELECT COALESCE(theme, 'non précisé') AS theme, COUNT(*) AS demandes
                                  FROM demandes {where} GROUP BY theme ORDER BY demandes DESC""", "couvert = 0")
        non_couverts_regions = requete("""SELECT COALESCE(theme, 'non précisé') AS theme, region,
                                          COUNT(*) AS demandes FROM demandes {where}
                                          GROUP BY theme, region ORDER BY demandes DESC""",
                                       "couvert = 0 AND region IS NOT NULL")
        services_regions = requete("""SELECT region, service, COUNT(*) AS demandes FROM demandes {where}
                                      GROUP BY region, service ORDER BY demandes DESC""", "region IS NOT NULL")
        resume = requete("""SELECT SUM(enfant) AS enfants, SUM(blocage IS NOT NULL) AS blocages,
                            SUM(couvert = 0) AS non_couverts, SUM(canal = 'vocal') AS vocal
                            FROM demandes {where}""")[0]
        themes = requete("""SELECT theme, COUNT(*) AS demandes FROM demandes {where}
                            GROUP BY theme ORDER BY demandes DESC""", "theme IS NOT NULL")
        blocages = requete("""SELECT service, blocage, COUNT(*) AS demandes FROM demandes {where}
                              GROUP BY service, blocage ORDER BY demandes DESC""", "blocage IS NOT NULL")
        provinces = requete("""SELECT province, COUNT(*) AS demandes, SUM(blocage IS NOT NULL) AS blocages,
                               SUM(distance_km > 20) AS loin FROM demandes {where}
                               GROUP BY province""", "province IS NOT NULL")
        intentions = requete("""SELECT intention, COUNT(*) AS demandes FROM demandes {where}
                                GROUP BY intention ORDER BY demandes DESC""")
        causes = requete("""SELECT blocage, COUNT(*) AS demandes FROM demandes {where}
                            GROUP BY blocage ORDER BY demandes DESC""", "blocage IS NOT NULL")
        semaines = requete("""SELECT strftime('%Y-%W', date) AS semaine, COUNT(*) AS demandes
                              FROM demandes {where} GROUP BY semaine ORDER BY semaine""")
        canaux = requete("SELECT canal, COUNT(*) AS demandes FROM demandes {where} GROUP BY canal")
        droits = requete("SELECT COUNT(*) AS n, SUM(secours) AS secours FROM demandes {where}",
                         "intention = 'droits_demarches'")[0]

    psh = effectifs_regions()
    for r in regions:
        effectif, score = psh.get(r["region"], (None, None))
        r["pour_1000_psh"] = round(1000 * r["demandes"] / effectif, 2) if effectif and r["demandes"] >= SEUIL else None
        r["score_priorite_offre"] = score
        r["taux_blocage"] = taux(r["blocages"], r["demandes"])
        r["part_enfant"] = taux(r["enfants"], r["demandes"])
        r["part_non_couverts"] = taux(r["non_couverts"], r["demandes"])
        r["part_loin"] = taux(r["loin"], r["demandes"])
        r["distance_moyenne_km"] = round(r["distance_moyenne_km"], 1) if r["distance_moyenne_km"] else None
    for s in services:
        s["taux_blocage"] = taux(s["blocages"], s["demandes"])
        s["part_enfant"] = taux(s["enfants"], s["demandes"])
    resume = {f"part_{cle}": taux(n or 0, total) for cle, n in resume.items()}
    par_province = {p["province"]: p for p in provinces}
    provinces = []
    for p in offre_provinces():
        d = par_province.get(p["province"], {"demandes": 0, "blocages": 0, "loin": 0})
        provinces.append({**p, "demandes": masquer(d["demandes"]), "taux_blocage": taux(d["blocages"], d["demandes"]),
                          "part_loin": taux(d["loin"], d["demandes"])})
    for liste in (services, regions, non_couverts, non_couverts_regions, services_regions, themes,
                  blocages, causes, intentions, semaines, canaux):
        for r in liste:
            for cle in ("demandes", "blocages", "enfants", "non_couverts", "loin"):
                if cle in r:
                    r[cle] = masquer(r[cle])

    return {
        "source": source, "total": total, "seuil": SEUIL,
        "resume": resume, "services": services, "regions": regions, "non_couverts": non_couverts,
        "non_couverts_regions": non_couverts_regions, "services_regions": services_regions, "themes": themes,
        "blocages": blocages, "causes": causes, "intentions": intentions, "provinces": provinces, "semaines": semaines, "canaux": canaux,
        "taux_secours": taux(droits["secours"] or 0, droits["n"]),
    }
