import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from utils import normalize

df = pd.read_excel("processed/essp_geocodes.xlsx")
df = df.dropna(subset=["Latitude", "Longitude"])

# Espaces en trop dans les textes de la source (y compris espaces insécables)
for col in ["Région", "Province/Délégation", "Commune", "Nom Etablissement", "Catégorie"]:
    df[col] = df[col].str.strip()

# Controle : chaque commune doit tomber dans sa province (communes homonymes)
prov = gpd.read_file("data/ref/provinces.geojson").set_index("nom_norm")
alias = pd.read_csv("data/ref/alias.csv")
alias = dict(zip(alias["alias"].map(normalize), alias["nom_norm"]))

geo = Nominatim(user_agent="bla_hwajez")
geocode = RateLimiter(geo.geocode, min_delay_seconds=1, max_retries=0, swallow_exceptions=False)

if "Precision" not in df.columns:
    df["Precision"] = "commune"

for (province, commune), lignes in df.groupby(["Province/Délégation", "Commune"]):
    p = prov.loc[alias.get(normalize(province), normalize(province))]
    point = lignes.iloc[0]
    if point["Precision"] == "commune" and p.geometry.covers(Point(point["Longitude"], point["Latitude"])):
        continue
    # nouvelle recherche limitée au rectangle de la province
    ouest, sud, est, nord = p.geometry.bounds
    try:
        lieu = geocode(f"{commune}, Maroc", viewbox=[(sud, ouest), (nord, est)], bounded=True)
    except Exception:
        lieu = None
    if lieu and p.geometry.covers(Point(lieu.longitude, lieu.latitude)):
        position = (lieu.latitude, lieu.longitude, "commune")
    else:
        position = (p["lat"], p["lon"], "province")
    df.loc[lignes.index, ["Latitude", "Longitude", "Precision"]] = position
    print(f"{commune.strip()} ({province}) : nouvelle position ({position[2]})")

df.to_excel("processed/essp_geocodes.xlsx", index=False)

gdf = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(df["Longitude"], df["Latitude"]),
    crs="EPSG:4326",
)
gdf.to_file("processed/essp.geojson", driver="GeoJSON")
print(len(gdf), "points exportés")
