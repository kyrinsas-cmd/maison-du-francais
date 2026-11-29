# Audios d'écoute du test de niveau (synthèse vocale)

Générés le 2026-11-05 avec Piper 1.8 (pas de service payant). Rien de tout ça ne tourne sur le site.

**Depuis le 2026-11-28 : synthèse par le service commun « tts » du serveur** (`~/ecole/outils`, `outils.tts`) : voix déjà installées,
rien à télécharger. Lancer les scripts avec `/opt/outils/venv/bin/python` (numpy, lameenc, psycopg y sont).

```sh
D=<dossier de travail>
sudo -u postgres psql -d maisondufrancais -Atc "SELECT json_agg(json_build_object('key',key,'level',level,'transcript',transcript))
  FROM placement_items WHERE section='listening'" | /opt/outils/venv/bin/python ~/maisondufrancais/ops/tts/gen_listening.py $D
```

Pour une nouvelle question d'écoute, ajouter sa clé dans `VOICE` (voix + locuteur) avant de lancer.
Licences des voix : SIWIS CC-BY 4.0, UPMC CC-BY-SA 4.0 (citer « Piper, voix SIWIS et UPMC » si on mentionne les sources).

## Audios des leçons (2026-11-14)

`gen_lessons.py` : textes et écoutes des leçons de `lessons_seed.py`, mêmes voix (SIWIS pour les professeures, UPMC jessica / pierre
pour les élèves ; personnages : `~/ecole/教材人物`). Lettres épelées une à une avec une pause (`SAY`), corrections de lecture (`FIX` : noms
chinois Guoguo et TangTang lus à peu près comme en chinois, Shanghai, liaison fautive dans « habites où » ; choix vérifiés par transcription).
```sh
/opt/outils/venv/bin/python ~/maisondufrancais/ops/tts/gen_lessons.py $D
sudo install -d -m 755 /tmp/audios-lecons && sudo cp $D/out/*.mp3 /tmp/audios-lecons/
sudo -u maisondufrancais sh -c "cd /var/www/maisondufrancais/app && ./venv/bin/python lesson_audio_import.py /tmp/audios-lecons" && sudo rm -r /tmp/audios-lecons
```
