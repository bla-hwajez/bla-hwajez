"""Le bot de bout en bout, en mode hors ligne (sans Gemini) : intention, RAG, vocal, journal."""
import io

from fastapi.testclient import TestClient

from app.main import app
from app.routes import voice

client = TestClient(app)


def envoyer(**corps):
    r = client.post("/assistant/message", json=corps)
    assert r.status_code == 200, r.text
    return r.json()


def test_salutation():
    r = envoyer(texte="salam")
    assert r["statut"] == "salutation" and "Bla Hwajez" in r["message"]
    assert r["source_intention"] == "mots_cles"
    assert envoyer(texte="السلام عليكم")["statut"] == "salutation"


def test_droits_attestation():
    r = envoyer(texte="kifach ndir l'attestation dyal l'i3aqa")
    assert r["statut"] == "droits_demarches"
    assert "khadamaty" in r["message"].lower()
    assert len(r["message"]) <= 1600


def test_droits_avec_ville_donne_le_coaph():
    r = envoyer(texte="بغيت ندير البطاقة ديال التران، أنا ف Azilal")
    assert r["statut"] == "droits_demarches"
    assert "COAPH Azilal" in r["message"]


def test_droits_en_arabe():
    r = envoyer(texte="شنو الوراق ديال شهادة الإعاقة")
    assert r["statut"] == "droits_demarches"


def test_sbitar_detecte_le_type():
    r = envoyer(texte="fin kayn sbitar f bni mlal")
    assert r["statut"] == "centres_trouves"
    assert "hopital" in {c["type"] for c in r["centres"]}


def test_hors_sujet():
    r = envoyer(texte="chno l jaw lyoum")
    assert r["statut"] in {"intention_inconnue", "droits_demarches"}
    assert envoyer(texte="xyz")["statut"] == "intention_inconnue"


def test_simulateur_et_tableau_servis():
    r = client.get("/")
    assert r.status_code == 200 and "WhatsApp" in r.text
    r = client.get("/tableau")
    assert r.status_code == 200 and "Bla Hwajez" in r.text


def test_journal_alimente_le_tableau():
    avant = client.get("/tableau-de-bord/demandes").json()["total"]
    for _ in range(5):
        envoyer(texte="ana f azilal")
    r = client.get("/tableau-de-bord/demandes").json()
    assert r["total"] == avant + 5
    assert any(x["region"] == "Béni Mellal-Khénifra" for x in r["regions"])


def test_vocal_sans_dependances(monkeypatch):
    monkeypatch.setattr(voice, "vocal_installe", lambda: False)
    r = client.post("/assistant/voice", files={"audio": ("v.webm", io.BytesIO(b"x"), "audio/webm")})
    assert r.status_code == 503


def test_vocal_suit_le_meme_chemin(monkeypatch):
    """Whisper remplacé par une fausse transcription : on teste tout le reste du chemin vocal."""
    monkeypatch.setattr(voice, "vocal_installe", lambda: True)
    monkeypatch.setattr(voice, "comprendre",
                        lambda chemin: {"brut": "ana f azilal", "corrige": "ana f azilal",
                                        "intention": "trouver_centre", "type_centre": None})
    r = client.post("/assistant/voice", files={"audio": ("v.webm", io.BytesIO(b"x"), "audio/webm")})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["transcription"] == "ana f azilal"
    assert j["statut"] == "centres_trouves" and j["centres"][0]["nom"] == "COAPH Azilal"


def test_vocal_format_refuse():
    r = client.post("/assistant/voice", files={"audio": ("v.txt", io.BytesIO(b"x"), "text/plain")})
    assert r.status_code == 400
