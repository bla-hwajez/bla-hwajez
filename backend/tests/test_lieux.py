import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.lieux import chercher_lieu, index_lieux

client = TestClient(app)


def test_75_provinces_chargees():
    provinces, communes = index_lieux()
    assert len({l[0]["nom"] for l in provinces.values()}) == 75
    assert len(communes) > 1000


@pytest.mark.parametrize("texte,attendu", [
    ("Azilal", "Azilal"),
    ("azilal", "Azilal"),
    ("ana f azilal", "Azilal"),
    ("Je suis à Tiznit", "Tiznit"),
    ("bni mlal", "Beni Mellal"),
    ("fkih ben saleh", "Fquih Ben Saleh"),
    ("casa", "Casablanca"),
    ("hay hassani", "Casablanca"),
    ("Khénifra", "Khénifra"),
    ("El Kelaa des Sraghna", "El Kelâat Es-Sraghna"),
    ("Azilale", "Azilal"),          # faute de frappe
    ("Ouarzazat", "Ouarzazate"),    # faute de frappe
])
def test_provinces(texte, attendu):
    r = chercher_lieu(texte)
    assert r["trouve"], r
    assert r["lieu"]["province"] == attendu


def test_commune():
    r = chercher_lieu("Demnate")
    assert r["trouve"] and r["lieu"]["niveau"] == "commune"
    assert r["lieu"]["province"] == "Azilal"


def test_inconnu():
    r = chercher_lieu("Paris")
    assert not r["trouve"] and r["candidats"] == []


def test_route_lieux():
    r = client.get("/lieux/chercher", params={"q": "ana f azilal"}).json()
    assert r["lieu"]["nom"] == "Azilal"


def test_proches_par_lieu():
    r = client.get("/centres/proches", params={"lieu": "ana f azilal", "type": "coaph", "limite": 1})
    assert r.status_code == 200
    j = r.json()
    assert j["lieu"]["nom"] == "Azilal"
    assert j["centres"][0]["nom"] == "COAPH Azilal"


def test_proches_lieu_inconnu():
    r = client.get("/centres/proches", params={"lieu": "Paris"})
    assert r.status_code == 404


def test_proches_sans_position():
    assert client.get("/centres/proches").status_code == 422


def test_gps_prioritaire_sur_lieu():
    r = client.get("/centres/proches", params={"lat": 34.02, "lon": -6.84, "lieu": "azilal", "type": "coaph", "limite": 1}).json()
    assert r["centres"][0]["nom"] == "COAPH Rabat"
    assert r["lieu"] is None


@pytest.mark.parametrize("texte", [
    "Mmi ma katqderch tmchi, chno n9der ndir lha ?", "salam", "bghit carte handicap",
    "ana f sidi", "oulad", "smiti fatima", "merci bzaf",
])
def test_pas_de_faux_positif(texte):
    assert not chercher_lieu(texte)["trouve"]


def test_province_placee_sur_sa_ville():
    r = chercher_lieu("Azilal")["lieu"]
    assert r["niveau"] == "province" and r["precision"] == "ville"
    assert abs(r["latitude"] - 31.96) < 0.05


def test_province_sans_ville_du_meme_nom():
    r = chercher_lieu("Chtouka Ait Baha")["lieu"]
    assert r["precision"] in {"province", "ville"}


@pytest.mark.parametrize("texte,commune,province", [
    ("El Attaouia El Kelaâ des Sraghna", "Laattaouia", "El Kelâat Es-Sraghna"),
    ("El Attaouia", "Laattaouia", "El Kelâat Es-Sraghna"),
    ("Tamallalt El Kelaâ des Sraghna", "Tamallalt", "El Kelâat Es-Sraghna"),
    ("Demnate Azilal", "Demnate", "Azilal"),
    ("ajdir taza", "Ajdir", "Taza"),   # la province lève l'ambiguïté
])
def test_commune_prioritaire_sur_province(texte, commune, province):
    r = chercher_lieu(texte)
    assert r["trouve"], r
    assert r["lieu"]["niveau"] == "commune"
    assert r["lieu"]["nom"] == commune and r["lieu"]["province"] == province


def test_province_seule_reste_province():
    assert chercher_lieu("El Kelaâ des Sraghna")["lieu"]["niveau"] == "province"
    assert chercher_lieu("ana f azilal")["lieu"]["niveau"] == "province"


def test_commune_dune_autre_province_ignoree():
    r = chercher_lieu("Demnate Tiznit")
    assert r["lieu"]["niveau"] == "province" and r["lieu"]["province"] == "Tiznit"
