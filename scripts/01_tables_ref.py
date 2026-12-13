import geopandas as gpd
from utils import normalize

PREFIXE = r"^(province|pr[ée]fecture)\s+(de\s+la\s+|de\s+l['’]|de\s+|du\s+|des\s+|d['’])?"

def lire(fichier):
    g = gpd.read_file(fichier)
    g = g[g.geometry.type.isin(["Polygon", "MultiPolygon"])].copy()
    g["nom"] = g["name:fr"].fillna(g["name"])
    g["iso"] = g["ISO3166-2"] if "ISO3166-2" in g.columns else ""
    g = g.dropna(subset=["nom"])
    g = g[~g["nom"].str.contains("ceuta|melilla|plazas de soberan", case=False)]
    return g[["nom", "iso", "geometry"]].dissolve(by="nom", aggfunc="first").reset_index()

def finaliser(g, sortie):
    g["nom_norm"] = g["nom"].apply(normalize)
    g["code"] = range(1, len(g) + 1)
    centre = g.to_crs(3857).geometry.representative_point().to_crs(4326)
    g["lat"] = centre.y
    g["lon"] = centre.x
    g["geometry"] = g.geometry.simplify(0.002, preserve_topology=True)
    g.to_file(f"data/ref/{sortie}.geojson", driver="GeoJSON")
    g.drop(columns="geometry").to_csv(f"data/ref/{sortie}.csv", index=False, encoding="utf-8-sig")
    print(sortie, ":", len(g), "lignes")

reg = lire("data/ref/regions_brut.geojson")
prov = lire("data/ref/provinces_brut.geojson")

prov["type"] = prov["nom"].str.contains(r"^pr[ée]fecture", case=False, regex=True).map(
    {True: "prefecture", False: "province"})
prov["nom"] = prov["nom"].str.replace(PREFIXE, "", regex=True, case=False).str.strip()

pts = prov.to_crs(3857).copy()
pts["geometry"] = pts.geometry.representative_point()
j = gpd.sjoin_nearest(pts[["geometry"]], reg.to_crs(3857)[["nom", "geometry"]].rename(columns={"nom": "region"}), how="left")
j = j[~j.index.duplicated(keep="first")]
prov["region"] = j["region"]
prov["region_norm"] = prov["region"].apply(normalize)

finaliser(reg, "regions")
finaliser(prov, "provinces")

print("Provinces sans région :", int(prov["region"].isna().sum()))
