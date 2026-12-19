"""Transcription des vocaux en darija (Whisper adapté à la darija).

Utilisation :
    from transcription import transcrire
    texte = transcrire("vocal.ogg")

Test en ligne de commande :
    python transcription.py vocal.ogg
"""
import sys
import time

import librosa
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline

MODEL_ID = "amineouaki/whisper-medium-darija-combined"
SAMPLE_RATE = 16000  # fréquence attendue par Whisper

device = "cuda:0" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if torch.cuda.is_available() else torch.float32

# Le modèle est chargé une seule fois, à l'import du fichier.
model = AutoModelForSpeechSeq2Seq.from_pretrained(
    MODEL_ID, dtype=dtype, low_cpu_mem_usage=True,
).to(device)
processor = AutoProcessor.from_pretrained(MODEL_ID)

asr = pipeline(
    "automatic-speech-recognition",
    model=model,
    tokenizer=processor.tokenizer,
    feature_extractor=processor.feature_extractor,
    dtype=dtype,
    device=device,
    generate_kwargs={
        "language": "arabic",
        "task": "transcribe",
        "no_repeat_ngram_size": 3,   # évite les répétitions en boucle
        "repetition_penalty": 1.2,
        "max_new_tokens": 128,
    },
)


def transcrire(chemin_audio: str) -> str:
    """Prend le chemin d'un vocal (.ogg, .wav, .mp3...) et renvoie son texte."""
    speech, _ = librosa.load(chemin_audio, sr=SAMPLE_RATE)
    speech, _ = librosa.effects.trim(speech, top_db=30)  # retire les silences
    result = asr({"raw": speech, "sampling_rate": SAMPLE_RATE})
    return result["text"].strip()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Utilisation : python transcription.py chemin_du_vocal.ogg")
        sys.exit(1)

    print(f"Modèle {MODEL_ID} chargé sur {device}")
    debut = time.time()
    print(transcrire(sys.argv[1]))
    print(f"({time.time() - debut:.1f} s)")
