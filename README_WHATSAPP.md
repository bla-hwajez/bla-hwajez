# Bla-Hwajez – WhatsApp Integration

## 1. Présentation

Cette partie du projet Bla-Hwajez concerne l'intégration d'un assistant conversationnel dans une interface simulant WhatsApp.

L'objectif est de permettre aux utilisateurs de rechercher des établissements adaptés à leurs besoins à travers des messages textuels, vocaux ou le partage de leur position GPS.

## 2. Fonctionnalités développées

- Réception et envoi de messages textuels.
- Détection des intentions avec Gemini.
- Recherche automatique de centres COAPH, ESSP et d'hôpitaux.
- Gestion des salutations et des demandes hors périmètre.
- Partage de position GPS.
- Calcul et classement des établissements selon leur proximité.
- Enregistrement et envoi de messages vocaux.
- Transcription vocale avec Whisper.
- Lecture audio des réponses.
- Animation de réflexion et de traitement vocal.
- Interface de conversation avec défilement indépendant et barre de saisie fixe.

## 3. Technologies utilisées

- Python
- FastAPI
- JavaScript
- HTML / CSS
- Gemini
- Whisper
- Browser Geolocation API
- Web Speech API
- MediaRecorder API

## 4. Lancement

### Backend

Depuis la racine du projet :

```powershell
$env:PYTHONPATH = "$PWD\transcription_temp"
python -m uvicorn app.main:app --app-dir .\backend_temp\backend --reload
```

### Simulateur WhatsApp

Dans un deuxième terminal :

```powershell
python -m http.server 5500
```

Ouvrir ensuite :

http://localhost:5500/whatsapp_simulator.html

Documentation API :

http://127.0.0.1:8000/docs

## 5. Architecture

- `whatsapp_simulator.html` : interface utilisateur et gestion des interactions.
- `backend_temp/backend/app/routes/assistant.py` : traitement des messages textuels.
- `backend_temp/backend/app/routes/voice.py` : réception et traitement des messages vocaux.
- `transcription_temp/` : composants de transcription et de compréhension vocale.

## 6. Limites actuelles

- L'interface est un simulateur et n'est pas encore connectée à l'API officielle WhatsApp.
- La reconnaissance vocale en français nécessite des améliorations.
- Certaines coordonnées géographiques des établissements sont approximatives.

## 7. État

Prototype fonctionnel : les principales interactions textuelles, vocales et géographiques ont été testées.