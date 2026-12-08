import pandas as pd
import geopandas as gpd

df = pd.read_excel("Downloads/essp_geocodes.xlsx")
df = df.dropna(subset=["Latitude", "Longitude"])

gdf = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(df["Longitude"], df["Latitude"]),
    crs="EPSG:4326",
)
gdf.to_file("Downloads/essp.geojson", driver="GeoJSON")
print(len(gdf), "points exportés")
