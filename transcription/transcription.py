import sys
import time
import tempfile
import os
import subprocess

import librosa
import torch
import imageio_ffmpeg

from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline


MODEL_ID = "amineouaki/whisper-medium-darija-combined"
SAMPLE_RATE = 16000  # Fréquence attendue par Whisper

device = "cuda:0" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if torch.cuda.is_available() else torch.float32


# Le modèle est chargé une seule fois, à l'import du fichier.
model = AutoModelForSpeechSeq2Seq.from_pretrained(
    MODEL_ID,
    dtype=dtype,
    low_cpu_mem_usage=True,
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
        "no_repeat_ngram_size": 3,
        "repetition_penalty": 1.2,
        "max_new_tokens": 128,
    },
)


def transcrire(chemin_audio: str) -> str:
    """Transcrit les vocaux WhatsApp (.mp4, .ogg, .webm, .wav, .mp3...)."""

    fichier_temp = None

    try:
        extension = os.path.splitext(chemin_audio)[1].lower()

        formats_a_convertir = [
            ".mp4",
            ".ogg",
            ".m4a",
            ".aac",
            ".opus",
            ".webm",
            ".mp3",
        ]

        # Conversion des formats audio en WAV
        if extension in formats_a_convertir:

            fichier_temp = tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False
            )

            fichier_temp.close()

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-i", chemin_audio,
                    "-vn",
                    "-ar", str(SAMPLE_RATE),
                    "-ac", "1",
                    "-f", "wav",
                    fichier_temp.name,
                ],
                check=True,
                capture_output=True,
            )

            chemin_audio = fichier_temp.name

        # Chargement du fichier audio
        speech, _ = librosa.load(
            chemin_audio,
            sr=SAMPLE_RATE
        )

        # Suppression des silences
        speech, _ = librosa.effects.trim(
            speech,
            top_db=30
        )

        # Transcription avec Whisper
        result = asr({
            "raw": speech,
            "sampling_rate": SAMPLE_RATE
        })

        return result["text"].strip()

    finally:

        # Suppression du fichier WAV temporaire
        if fichier_temp and os.path.exists(fichier_temp.name):
            os.remove(fichier_temp.name)


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Utilisation : python transcription.py chemin_du_vocal.ogg")
        sys.exit(1)

    print(f"Modèle {MODEL_ID} chargé sur {device}")

    debut = time.time()

    print(transcrire(sys.argv[1]))

    print(f"({time.time() - debut:.1f} s)")