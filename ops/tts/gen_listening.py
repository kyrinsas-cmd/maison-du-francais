"""Audios des questions d'écoute du test de niveau, par synthèse vocale Piper (hors du site, une seule fois).

Voix : fr_FR-siwis-medium (CC-BY 4.0) et fr_FR-upmc-medium, locuteurs jessica / pierre (CC-BY-SA 4.0),
https://huggingface.co/rhasspy/piper-voices. Chaque texte est lu 2 fois (comme au DELF), plus lentement en A1/A2.
Synthèse : service commun « tts » du serveur (~/ecole/outils), lancer avec /opt/outils/venv/bin/python.
Mode d'emploi : ops/tts/README.md. Les MP3 sortent dans <dossier>/out/<clé>.mp3, puis on les envoie
dans /admin/tests/questions (bouton « Envoyer l'audio ») ou comme en 2026-11-05 (voir NOTES).
"""
import json, os, sys
import numpy as np
from outils import tts
D = sys.argv[1]
os.makedirs(f"{D}/out", exist_ok=True)
V = {"siwis": "fr_FR-siwis-medium", "upmc": "fr_FR-upmc-medium"}
SPEED = {"A1": 1.25, "A2": 1.15, "B1": 1.05, "B2": 1.0}   # length_scale : > 1 = plus lent
VOICE = {"a1-l1": ("upmc", 1), "a1-l2": ("siwis", None), "a1-l3": ("upmc", 0), "a2-l1": ("siwis", None), "a2-l2": ("upmc", 1), "a2-l3": ("upmc", 0),
         "b1-l1": ("siwis", None), "b1-l2": ("upmc", 1), "b1-l3": ("upmc", 0), "b2-l1": ("upmc", 0), "b2-l2": ("siwis", None), "b2-l3": ("upmc", 1)}
items = json.load(sys.stdin)
for it in items:
    vname, spk = VOICE[it["key"]]
    once, sr = tts.synth_array(it["transcript"], V[vname], speaker=spk, length_scale=SPEED[it["level"]], noise_scale=0.6, noise_w_scale=0.7)
    pcm = np.concatenate([tts.silence(sr, 0.6), once, tts.silence(sr, 2.5), once, tts.silence(sr, 0.8)])
    mp3 = tts.to_mp3(pcm, sr)
    open(f"{D}/out/{it['key']}.mp3", "wb").write(mp3)
    print(it["key"], vname, spk, f"{len(pcm)/sr:.1f}s", f"{len(mp3)//1024} Ko")
