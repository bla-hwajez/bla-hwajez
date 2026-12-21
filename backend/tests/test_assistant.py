import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def envoyer(**corps):
    r = client.post("/assistant/message", json=corps)
    assert r.status_code == 200, r.text
    return r.json()


def test_demo_azilal_par_texte():
    r = envoyer(texte="ana f azilal")
    assert r["statut"] == "centres_trouves"
    assert r["centres"][0]["nom"] == "COAPH Azilal"
    assert "0700099470" in r["message"]
    assert "أقرب" in r["message"]
    assert "google.com/maps" in r["message"]
    assert r["lieu"]["nom"] == "Azilal"


def test_par_position():
    r = envoyer(latitude=34.02, longitude=-6.84)
    assert r["statut"] == "centres_trouves"
    assert r["centres"][0]["nom"] == "COAPH Rabat"
    assert r["lieu"] is None
    assert "صيفط ليا الموقع" not in r["message"]  # déjà la position exacte


def test_lieu_inconnu():
    r = envoyer(texte="fin kayn coaph?")
    assert r["statut"] == "lieu_inconnu"
    assert "الموقع" in r["message"] and r["centres"] == []


def test_question_sans_lieu_va_au_rag():
    # « Ma mère ne peut pas marcher, que puis-je faire ? » : une question de droits, pas une recherche de centre
    r = envoyer(texte="Mmi ma katqderch tmchi, chno n9der ndir lha ?")
    assert r["statut"] == "droits_demarches" and r["message"]


def test_message_vide():
    assert envoyer()["statut"] == "lieu_inconnu"


def test_lieu_ambigu():
    r = envoyer(texte="ajdir")
    assert r["statut"] == "lieu_ambigu"
    assert len(r["candidats"]) >= 2
    assert "إقليم" in r["message"]


def test_hopital():
    r = envoyer(texte="bni mlal", type_centre="hopital", limite=1)
    assert r["centres"][0]["type"] == "hopital"
    assert "السبيطارات" in r["message"]


def test_coaph_sans_telephone():
    r = envoyer(texte="Khénifra", limite=1)
    assert r["centres"][0]["nom"] == "COAPH Khénifra"
    assert "النمرة ماكايناش" in r["message"]


def test_longueur_whatsapp():
    r = envoyer(texte="casa", limite=20)
    assert len(r["message"]) <= 1600


@pytest.mark.parametrize("corps", [{"latitude": 34.0}, {"latitude": 48.8, "longitude": 2.3},
                                   {"texte": "x", "type_centre": "pharmacie"}])
def test_entrees_invalides(corps):
    assert client.post("/assistant/message", json=corps).status_code == 422


def test_azilal_distance_depuis_la_ville():
    r = envoyer(texte="ana f azilal", limite=1)
    assert r["centres"][0]["distance_km"] < 2


def test_sbitar_donne_hopital_et_essp():
    # El Attaouia n'a pas d'hôpital : on voit son centre de santé (0 km) puis l'hôpital de Tamallalt (20 km)
    r = envoyer(texte="El Attaouia El Kelâat Es-Sraghna", type_centre="hopital", limite=2)
    assert r["lieu"]["niveau"] == "commune"
    assert [c["type"] for c in r["centres"]] == ["essp", "hopital"]
    assert r["centres"][1]["commune"] == "Tamallalt"
    assert "المراكز الصحية" in r["message"]


def test_sbitar_garde_toujours_un_hopital():
    r = envoyer(latitude=31.96, longitude=-6.57, type_centre="hopital", limite=5)
    types = [c["type"] for c in r["centres"]]
    assert types.count("hopital") == 1 and types.count("essp") == 4
    dists = [c["distance_km"] for c in r["centres"]]
    assert dists == sorted(dists)


def test_limite_1_donne_un_hopital():
    assert envoyer(texte="bni mlal", type_centre="hopital", limite=1)["centres"][0]["type"] == "hopital"


def test_coaph_et_essp_inchanges():
    assert {c["type"] for c in envoyer(texte="azilal", type_centre="coaph")["centres"]} == {"coaph"}
    assert {c["type"] for c in envoyer(texte="azilal", type_centre="essp", limite=3)["centres"]} == {"essp"}


def test_route_centres_proches_reste_hopitaux_seulement():
    r = client.get("/centres/proches", params={"lat": 31.96, "lon": -6.57, "type": "hopital", "limite": 5}).json()
    assert {c["type"] for c in r["centres"]} == {"hopital"}


def test_message_lieu_inconnu_demande_commune_et_province():
    m = envoyer(texte="fin kayn markaz")["message"]
    assert "الإقليم" in m and "الموقع" in m
    # l'exemple donné dans le message doit être reconnu par la recherche
    r = envoyer(texte="Demnate Azilal")
    assert r["statut"] == "centres_trouves" and r["lieu"]["nom"] == "Demnate"
