import re
from unidecode import unidecode

def normalize(s):
    return re.sub(r"[^a-z0-9]+", " ", unidecode(str(s)).lower()).strip()
