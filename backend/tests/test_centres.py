import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.centres import distances_km, get_centres

client = TestClient(app)
RABAT = (34.0209, -6.8416)
AZILAL = (31.9616, -6.5718)


def test_donnees_completes():
    df = get_centres()
    assert len(df) == 3512
    assert df["type"].value_counts().to_dict() == {"essp": 3248, "hopital": 184, "coaph": 80}
    assert df["id"].is_unique


def test_telephone_garde_le_zero():
    c = client.get("/centres/COAPH_004").json()
    assert c["telephone"] == "0600059095"


def test_haversine_rabat_casablanca():
    d = distances_km(*RABAT, [33.5731], [-7.5898])[0]
    assert 85 < d < 90


def test_proches_tries_et_filtres():
    r = client.get("/centres/proches", params={"lat": RABAT[0], "lon": RABAT[1], "type": "coaph", "limite": 5}).json()
    assert r["nombre"] == 5
    dists = [c["distance_km"] for c in r["centres"]]
    assert dists == sorted(dists)
    assert all(c["type"] == "coaph" for c in r["centres"])
    assert r["centres"][0]["nom"] == "COAPH Rabat"


def test_azilal_coaph_le_plus_proche():
    r = client.get("/centres/proches", params={"lat": AZILAL[0], "lon": AZILAL[1], "type": "coaph", "limite": 1}).json()
    assert r["centres"][0]["province"] in {"Azilal", "Béni Mellal"}


def test_json_sans_nan():
    r = client.get("/centres/proches", params={"lat": RABAT[0], "lon": RABAT[1], "type": "essp"})
    assert r.status_code == 200
    assert "NaN" not in r.text
    assert r.json()["centres"][0]["telephone"] is None


def test_rayon_vide():
    r = client.get("/centres/proches", params={"lat": 23.7, "lon": -15.9, "type": "coaph", "rayon_km": 1}).json()
    assert r["nombre"] == 0


@pytest.mark.parametrize("params", [{"lat": 48.8, "lon": 2.3}, {"lat": 34, "lon": -6.8, "type": "pharmacie"}, {"lat": 34}])
def test_parametres_invalides(params):
    assert client.get("/centres/proches", params=params).status_code == 422


def test_centre_inconnu():
    assert client.get("/centres/XXX").status_code == 404


def test_health():
    assert client.get("/health").json()["centres"] == 3512
