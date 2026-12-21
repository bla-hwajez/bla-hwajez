from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_12_regions_triees():
    r = client.get("/tableau-de-bord/regions").json()
    assert len(r) == 12
    assert [x["rang_priorite"] for x in r] == list(range(1, 13))
    assert r[0]["region"] == "Tanger-Tétouan-Al Hoceïma"  # score v2 (calcul_nouveau_score.py)
    assert all(x["iso"] and x["latitude"] for x in r)
    assert all(x["prevalence_rural"] is not None for x in r)


def test_comptes_coherents_avec_centres():
    r = client.get("/tableau-de-bord/regions").json()
    assert sum(x["nombre_coaph"] for x in r) == 80
    assert sum(x["nombre_essp"] for x in r) == 3248
    assert sum(x["nombre_hopitaux"] for x in r) == 184


def test_region_par_iso():
    r = client.get("/tableau-de-bord/regions/ma-05")
    assert r.status_code == 200 and r.json()["region"] == "Béni Mellal-Khénifra"
    assert client.get("/tableau-de-bord/regions/MA-99").status_code == 404


def test_national():
    r = client.get("/tableau-de-bord/national").json()
    assert r["hcp"]["effectif_psh"] == 1734766
    assert r["centres"] == {"coaph": 80, "essp": 3248, "hopital": 184}
    assert sum(r["regions_par_niveau"].values()) == 12


def test_carte_regions():
    g = client.get("/tableau-de-bord/carte/regions").json()
    assert g["type"] == "FeatureCollection" and len(g["features"]) == 12
    assert all("score_priorite" in f["properties"] for f in g["features"])
    assert all(f["geometry"] for f in g["features"])


def test_carte_centres_filtre():
    g = client.get("/tableau-de-bord/carte/centres", params={"type": "coaph"}).json()
    assert len(g["features"]) == 80
    g = client.get("/tableau-de-bord/carte/centres", params={"type": "coaph", "region": "Oriental"}).json()
    assert len(g["features"]) == 8
    assert len(client.get("/tableau-de-bord/carte/centres").json()["features"]) == 3512


def test_pas_de_nan():
    for url in ["/tableau-de-bord/regions", "/tableau-de-bord/national", "/tableau-de-bord/carte/regions"]:
        assert "NaN" not in client.get(url).text
