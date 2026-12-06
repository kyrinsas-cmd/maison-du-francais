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
import re
import sys

import numpy as np

from outils import tts, voix

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "app"))

# Personnages du manuel (jeu commun des sites, ~/ecole/教材人物) → voix : Mme Claire = siwis, filles = jessica, garçons = pierre
WHO = {"Mme Claire": "mmeclaire", "Alicia": "claire", "Les enfants": "fille", "Clara": "clara", "Alice": "fille", "Guoguo": "guoguo", "TangTang": "tangtang",
       "Clarysse": "clarysse", "Erwan": "garcon", "Victor": "victor", "Alexandre": "garcon", "François": "garcon", "Lili": "lili", "Kiko": "kiko", "M. Thomas": "thomas", "Mme Lin": "lin", "Sophie": "sophie", "M. Chen": "chen", "陈老师": "chen"}
# Personnages qui ont leur propre voix (service commun « voix », Qwen3-TTS depuis le 2026-11-30, voix d'enfants réels avec l'accord
# des parents, filigrane actif ; ~/ecole/教材人物/README.md). Les épellations lettre par lettre restent à la voix Piper de remplacement.
CLONES = {"clara": "fille", "clarysse": "fille", "mmeclaire": "claire", "lili": "fille", "guoguo": "fille", "tangtang": "fille", "victor": "garcon", "kiko": "garcon", "thomas": "garcon", "lin": "claire", "sophie": "claire", "chen": "garcon"}
RETAKE = {}   # (voix, texte) → seed : prise imposée, choisie à l'écoute (sinon : vérification par transcription, jusqu'à 6 prises)
SPLIT = set()   # (voix, texte) : dites phrase par phrase, si le modèle répète un mot en une fois
# Épellations : une lettre à la fois, avec une pause (plus net, comme une dictée)
SAY = {"E - R - W - A - N.": ["e.", "ère.", "double vé.", "a.", "ène."],
       "A - L - I - C - E.": ["a.", "elle.", "i.", "cé.", "e."],
       "zède, o, e accent aigu. Zoé.": ["zède.", "o.", "e accent aigu.", "Zoé."],
       "vé, i, cé, té, o, ère. Victor.": ["vé.", "i.", "cé.", "té.", "o.", "ère.", "Victor."]}
SEGMENTS = {
    ("a1-u1-l1", "s1"): [("clara", "Bonsoir, madame !"), ("claire", "Bonsoir, Clara !")],
    ("a1-u1-l1", "s2"): [("clara", "Salut, Victor ! Ça va ?"), ("victor", "Ça va bien, merci !")],
    ("a1-u1-l2", "n1"): [("claire", "Bonjour ! Comment tu t'appelles ?"), ("garcon", "Je m'appelle Alexandre.")],
    ("a1-u1-l2", "n2"): [("garcon", "C'est ma copine. Elle s'appelle Alice.")],
    ("a1-u1-l3", "a1"): [("fille", "zède, o, e accent aigu. Zoé.")],
    ("a1-u1-l3", "a2"): [("claire", "ji.")],
    ("a1-u1-l4", "m1"): [("claire", "Erwan, tu as quel âge ?"), ("garcon", "J'ai huit ans.")],
    ("a1-u1-l4", "m2"): [("claire", "quatorze.")],
    ("a1-u1-l5", "p1"): [("garcon", "Alice, tu habites où ?"), ("fille", "J'habite à Paris.")],
    ("a1-u1-l5", "p2"): [("fille", "Je suis française.")],
    ("a1-u1-l6", "r1"): [("garcon", "Je m'appelle Alexandre. J'ai quatorze ans.")],
    ("a1-u1-l6", "r2"): [("fille", "Je m'appelle Alice. J'habite à Paris, en France.")],
    ("a1-u1-politesse", "o1"): [("clara", "Madame, je ne comprends pas. Vous pouvez répéter, s'il vous plaît ?")],
    ("a1-u1-politesse", "o2"): [("fille", "Merci beaucoup, Erwan !"), ("garcon", "De rien !")],
    ("a1-u1-langues", "g1"): [("fille", "Je m'appelle Alice. Je parle français et anglais.")],
    ("a1-u1-langues", "g2"): [("claire", "Alexandre, tu parles chinois ?"), ("garcon", "Oui, un peu !")],
    ("a1-u1-quiestce", "q1"): [("claire", "Voici Erwan. Il a huit ans. Il habite à Paris.")],
    ("a1-u1-quiestce", "q2"): [("fille", "C'est mon amie. Elle s'appelle Zoé. Elle est française.")],
    ("a1-u1-jeux", "j1"): [("guoguo", "J'ai dix ans. Je suis chinoise. J'habite à Shanghai. Qui suis-je ?")],
    ("a1-u1-jeux", "j2"): [("fille", "Je m'appelle Alice. J'ai quatorze ans. J'habite à Paris.")],
    ("a1-u1-sons", "v1"): [("claire", "tout.")], ("a1-u1-sons", "v2"): [("claire", "tu.")], ("a1-u1-sons", "v3"): [("claire", "Tu as dix ans ?")],
    ("a1-u1-projet", "k1"): [("fille", "Je m'appelle Alice. Je suis française. J'habite à Paris.")],
    ("a1-u1-test", "t1"): [("tangtang", "Je m'appelle TangTang. J'ai dix ans.")],
    ("a1-u1-test", "t2"): [("claire", "Tu habites où ?"), ("garcon", "J'habite à Pékin.")],
    ("a1-u1-test", "t3"): [("fille", "Bonsoir, madame !")],
    ("a1-u1-test", "t4"): [("garcon", "vé, i, cé, té, o, ère. Victor.")],
}
# Liaison nombre + « ans » : écrits séparément, les deux mots sont lus avec chacun leur accent, comme coupés
# (« quatorze | ans »). Collés, la voix lit [katɔʁzɑ̃], comme on le dit. Vérifié sur les phonèmes de Piper (espeak).
LIAISONS = [(n + " ans", j) for n, j in [("deux", "deuzans"), ("trois", "troizans"), ("quatre", "quatrans"), ("cinq", "cinquans"),
            ("six", "sizans"), ("huit", "huitans"), ("neuf", "neuvans"), ("dix", "dizans"), ("onze", "onzans"), ("douze", "douzans"),
            ("treize", "treizans"), ("quatorze", "quatorzans"), ("quinze", "quinzans"), ("seize", "seizans"), ("vingt", "vingtans")]]
FIX = LIAISONS + [("Guoguo", "Gouo gouo"), ("TangTang", "Tan-tan"), ("Shanghai", "Changhaï"), ("habites où", "habite où")]   # noms chinois lus à peu près comme en chinois (vérifié par transcription) ; sans liaison en [z]
# Prononciation propre à une voix (choisie à l'oreille par l'utilisateur) : phonèmes bruts entre [[ ]].
# Voix de garçon : « Erwan » sinon avalé après « je m'appelle » (2026-11-29, choix « garcon-2 »).
FIX_VOICE = {"garcon": [("Erwan", "[[ ɛʁwˈan ]]")]}
SPEED = 1.2          # length_scale : > 1 = plus lent (A1)


def main(folder):
    from lessons_seed import LESSONS
    vs = {"siwis": "fr_FR-siwis-medium", "upmc": "fr_FR-upmc-medium"}
    voice = {"claire": ("siwis", None), "fille": ("upmc", 0), "garcon": ("upmc", 1)}
    sr = 22050

    def say(who, text):
        if (who, text) in SPLIT:
            parts = re.findall(r"[^!?.]+[!?.]", text)
            return np.concatenate([x for p in parts for x in (say(who, p.strip()), sil(0.25))])
        if who in CLONES and not isinstance(SAY.get(text), list):
            a, r, seed, score, heard = voix.say_checked(text, "fr", who, seed=RETAKE.get((who, text)))
            print(f"    {who} prise {seed} score {score:.2f}" + ("" if score >= 0.9 else f"  À ÉCOUTER : {text} → {heard}"), flush=True)
            a = np.interp(np.arange(0, len(a) * sr / r) * r / sr, np.arange(len(a)), a).astype(np.float32)   # 24 → 22,05 kHz
            return a / (np.max(np.abs(a)) or 1) * 0.75
        who = CLONES.get(who, who)
        name, spk = voice[who]
        if isinstance(SAY.get(text), list):
            return np.concatenate([x for piece in SAY[text] for x in (say(who, piece), sil(0.45))])
        text = SAY.get(text, text)
        for a, b in FIX:
            text = text.replace(a, b)
        for a, b in FIX_VOICE.get(who, []):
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
