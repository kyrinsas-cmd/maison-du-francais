"""Audios des leçons pilotes (lessons_seed.py) par synthèse vocale Piper, hors du site (2026-11-14, demande de l'utilisateur :
« les enregistrements, utilise les tiens pour l'instant »). À remplacer par la voix d'un professeur quand c'est possible.

Voix (comme les écoutes du test de niveau) : fr_FR-siwis-medium (CC-BY 4.0) pour Mme Claire ; fr_FR-upmc-medium
(CC-BY-SA 4.0), locutrice jessica pour les filles, locuteur pierre pour les garçons.
Texte de la leçon : chaque réplique une fois, avec la voix du personnage. Écoutes des exercices : SEGMENTS ci-dessous, lus deux
fois avec une pause, comme au DELF. Les lettres épelées sont écrites comme elles se prononcent (SAY).
Sortie : <dossier>/out/<clé>__<piste>.mp3, puis import :
  sudo install -d -m 755 /tmp/audios-lecons && sudo cp <dossier>/out/*.mp3 /tmp/audios-lecons/
  sudo -u maisondufrancais sh -c "cd /var/www/maisondufrancais/app && ./venv/bin/python lesson_audio_import.py /tmp/audios-lecons"
Synthèse : service commun « tts » du serveur (~/ecole/outils). Lancer avec /opt/outils/venv/bin/python ops/tts/gen_lessons.py <dossier>
Mode d'emploi : ops/tts/README.md."""
import os
import sys

import numpy as np

from outils import tts

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "app"))

# Personnages du manuel (jeu commun des sites, ~/ecole/教材人物) → voix : Mme Claire = siwis, filles = jessica, garçons = pierre
WHO = {"Mme Claire": "claire", "Les enfants": "fille", "Emma": "fille", "Chloé": "fille",
       "Chenchen": "garcon", "Louis": "garcon", "Adam": "garcon", "Hugo": "garcon", "Lèlè": "garcon"}
# Épellations : une lettre à la fois, avec une pause (plus net, comme une dictée)
SAY = {"C - H - E - N - C - H - E - N.": ["cé.", "ache.", "e.", "ène.", "cé.", "ache.", "e.", "ène."],
       "C - H - L - O - E accent aigu.": ["cé.", "ache.", "elle.", "o.", "e accent aigu."],
       "zède, o, e accent aigu. Zoé.": ["zède.", "o.", "e accent aigu.", "Zoé."],
       "a, dé, a, aime. Adam.": ["a.", "dé.", "a.", "aime.", "Adam."]}
SEGMENTS = {
    ("a1-u1-l1", "s1"): [("fille", "Bonsoir, madame !"), ("claire", "Bonsoir, Emma !")],
    ("a1-u1-l1", "s2"): [("fille", "Salut, Louis ! Ça va ?"), ("garcon", "Ça va bien, merci !")],
    ("a1-u1-l2", "n1"): [("claire", "Bonjour ! Comment tu t'appelles ?"), ("garcon", "Je m'appelle Hugo.")],
    ("a1-u1-l2", "n2"): [("garcon", "C'est ma copine. Elle s'appelle Chloé.")],
    ("a1-u1-l3", "a1"): [("fille", "zède, o, e accent aigu. Zoé.")],
    ("a1-u1-l3", "a2"): [("claire", "ji.")],
    ("a1-u1-l4", "m1"): [("claire", "Louis, tu as quel âge ?"), ("garcon", "J'ai dix ans.")],
    ("a1-u1-l4", "m2"): [("claire", "quatorze.")],
    ("a1-u1-l5", "p1"): [("garcon", "Chloé, tu habites où ?"), ("fille", "J'habite à Lyon.")],
    ("a1-u1-l5", "p2"): [("fille", "Je suis française.")],
    ("a1-u1-l6", "r1"): [("garcon", "Je m'appelle Hugo. J'ai quatorze ans.")],
    ("a1-u1-l6", "r2"): [("fille", "Je m'appelle Chloé. J'habite à Lyon, en France.")],
    ("a1-u1-politesse", "o1"): [("fille", "Madame, je ne comprends pas. Vous pouvez répéter, s'il vous plaît ?")],
    ("a1-u1-politesse", "o2"): [("fille", "Merci beaucoup, Chenchen !"), ("garcon", "De rien !")],
    ("a1-u1-langues", "g1"): [("fille", "Je m'appelle Chloé. Je parle français et anglais.")],
    ("a1-u1-langues", "g2"): [("claire", "Hugo, tu parles chinois ?"), ("garcon", "Oui, un peu !")],
    ("a1-u1-quiestce", "q1"): [("claire", "Voici Chenchen. Il a dix ans. Il habite à Shanghai.")],
    ("a1-u1-quiestce", "q2"): [("fille", "C'est mon amie. Elle s'appelle Zoé. Elle est française.")],
    ("a1-u1-jeux", "j1"): [("garcon", "J'ai dix ans. Je suis chinois. J'habite à Shanghai. Qui suis-je ?")],
    ("a1-u1-jeux", "j2"): [("fille", "Je m'appelle Chloé. J'ai seize ans. J'habite à Lyon.")],
    ("a1-u1-sons", "v1"): [("claire", "tout.")], ("a1-u1-sons", "v2"): [("claire", "tu.")], ("a1-u1-sons", "v3"): [("claire", "Tu as dix ans ?")],
    ("a1-u1-projet", "k1"): [("fille", "Je m'appelle Chloé. Je suis française. J'habite à Lyon.")],
    ("a1-u1-test", "t1"): [("garcon", "Je m'appelle Lèlè. J'ai six ans.")],
    ("a1-u1-test", "t2"): [("claire", "Tu habites où ?"), ("garcon", "J'habite à Pékin.")],
    ("a1-u1-test", "t3"): [("fille", "Bonsoir, madame !")],
    ("a1-u1-test", "t4"): [("garcon", "a, dé, a, aime. Adam.")],
}
FIX = [("Chenchen", "Tchenne-Tchenne"), ("Shanghai", "Changhaï"), ("habites où", "habite où")]   # noms chinois lus à peu près comme en chinois (vérifié par transcription) ; sans liaison en [z]
SPEED = 1.2          # length_scale : > 1 = plus lent (A1)


def main(folder):
    from lessons_seed import LESSONS
    vs = {"siwis": "fr_FR-siwis-medium", "upmc": "fr_FR-upmc-medium"}
    voice = {"claire": ("siwis", None), "fille": ("upmc", 0), "garcon": ("upmc", 1)}
    sr = 22050

    def say(who, text):
        name, spk = voice[who]
        if isinstance(SAY.get(text), list):
            return np.concatenate([x for piece in SAY[text] for x in (say(who, piece), sil(0.45))])
        text = SAY.get(text, text)
        for a, b in FIX:
            text = text.replace(a, b)
        return tts.synth_array(text, vs[name], speaker=spk, length_scale=SPEED, noise_scale=0.6, noise_w_scale=0.7)[0]

    def sil(s):
        return tts.silence(sr, s)

    os.makedirs(os.path.join(folder, "out"), exist_ok=True)
    for L in LESSONS:
        c = L["content"]
        for a in c.get("audio", []):
            slot = a["id"]
            if c.get("text", {}).get("audio") == slot:
                parts = [sil(0.5)]
                for line in c["text"]["lines"]:
                    parts += [say(WHO.get(line["who"], "claire"), line["t"]), sil(0.7)]
                pcm = np.concatenate(parts)
            else:
                once = np.concatenate([x for who, t in SEGMENTS[(L["key"], slot)] for x in (say(who, t), sil(0.8))])
                pcm = np.concatenate([sil(0.6), once, sil(2.5), once, sil(0.5)])
            mp3 = tts.to_mp3(pcm, sr)
            open(os.path.join(folder, "out", f"{L['key']}__{slot}.mp3"), "wb").write(mp3)
            print(L["key"], slot, f"{len(pcm) / sr:.1f} s", f"{len(mp3) // 1024} Ko")


if __name__ == "__main__":
    main(sys.argv[1])
