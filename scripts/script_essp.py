import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geo = Nominatim(user_agent="bla_hwajez")
geocode = RateLimiter(geo.geocode, min_delay_seconds=1)
cles = ["Commune", "Province/Délégation"]

df = pd.read_excel("Downloads/essp-2025.xlsx")
df = df.drop([0, 1, 2], axis=0)
df = df.drop(columns=["Unnamed: 5", "Unnamed: 6", "Unnamed: 7", "Unnamed: 8"])
df.rename(columns={"Unnamed: 0": "Région",
                   "Unnamed: 1": "Province/Délégation",
                   "Unnamed: 2": "Commune",
                   "Unnamed: 3": "Nom Etablissement",
                   "Unnamed: 4": "Catégorie"}, inplace=True)
df = df.drop(3, axis=0)
df = df.reset_index(drop=True)
df.to_csv("Downloads/essp-cleaned-2025.csv")

communes = df[cles].drop_duplicates().copy()
communes["Adresse"] = communes["Commune"] + ", " + communes["Province/Délégation"] + ", Maroc"
communes["Lieu"] = communes["Adresse"].apply(geocode)
communes["Latitude"] = communes["Lieu"].apply(lambda l: l.latitude if l else None)
communes["Longitude"] = communes["Lieu"].apply(lambda l: l.longitude if l else None)
df = df.merge(communes[cles + ["Latitude", "Longitude"]], on=cles, how="left")

communes_vides = df[df["Latitude"].isna()][cles].drop_duplicates().copy()
communes_vides["Lieu"] = (communes_vides["Commune"] + ", Maroc").apply(geocode)
communes_vides["Lat2"] = communes_vides["Lieu"].apply(lambda l: l.latitude if l else None)
communes_vides["Lon2"] = communes_vides["Lieu"].apply(lambda l: l.longitude if l else None)

reste = communes_vides["Lat2"].isna()
lieux = (communes_vides.loc[reste, "Province/Délégation"] + ", Maroc").apply(geocode)
communes_vides.loc[reste, "Lat2"] = lieux.apply(lambda l: l.latitude if l else None)
communes_vides.loc[reste, "Lon2"] = lieux.apply(lambda l: l.longitude if l else None)

df = df.merge(communes_vides[cles + ["Lat2", "Lon2"]], on=cles, how="left")
df["Latitude"] = df["Latitude"].fillna(df["Lat2"])
df["Longitude"] = df["Longitude"].fillna(df["Lon2"])
df = df.drop(columns=["Lat2", "Lon2"])

df.to_excel("Downloads/essp_geocodes.xlsx", index=False)
