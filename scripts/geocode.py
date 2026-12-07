import json, os
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geo = Nominatim(user_agent="bla-hwajez-hackathon", timeout=10)
# règle de Nominatim : 1 requête par seconde maximum
_geocode = RateLimiter(geo.geocode, min_delay_seconds=1, max_retries=3,
                       error_wait_seconds=5, swallow_exceptions=False)

CACHE = "data/ref/geocode_cache.json"
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
prov = pd.read_csv("data/ref/provinces.csv").set_index("nom_norm")

def localiser(lieu, province_norm=None):
    """Renvoie {'lat', 'lon', 'methode'} : osm, centroide_province ou echec."""
    cle = f"{lieu}|{province_norm}"
    if cle in cache:
        return cache[cle]
    r = _geocode(f"{lieu}, {province_norm or ''}, Maroc")
    if r:
        res = {"lat": r.latitude, "lon": r.longitude, "methode": "osm"}
    elif province_norm in prov.index:
        p = prov.loc[province_norm]
        res = {"lat": float(p.lat), "lon": float(p.lon), "methode": "centroide_province"}
    else:
        res = {"lat": None, "lon": None, "methode": "echec"}
    cache[cle] = res
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return res
