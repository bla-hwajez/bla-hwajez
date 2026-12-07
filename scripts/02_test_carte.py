import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

prov = gpd.read_file("data/ref/provinces.geojson")
reg = gpd.read_file("data/ref/regions.geojson")

ax = prov.plot(figsize=(8, 10), color="#e8f1f8", edgecolor="white", linewidth=0.5)
reg.boundary.plot(ax=ax, color="#1b3a5c", linewidth=1.2)
plt.axis("off")
plt.savefig("data/ref/carte_test.png", dpi=150, bbox_inches="tight")
print("OK : data/ref/carte_test.png")
