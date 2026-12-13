# Fiche d'identité — maisondufrancais.fr (法语之家 · Maison du français)

> Lire ensuite `NOTES.md` (détail du code et des décisions). Règles communes du serveur : `~/.claude/CLAUDE.md`.
> Cette session ne travaille que sur ce site. Pour le serveur entier, utiliser la session `~/ecole`.

## Le site
- **But :** école de français en ligne pour des enfants en Chine. Les classes ont lieu en direct, 5 élèves au plus, avec des professeurs de FLE basés en France. Parcours A1 → B2, DELF Prim et Junior.
- **Langues :** chinois simplifié à la racine `/`, français sous `/fr/`. L'administration est en français ; les espaces connectés sont dans la langue de l'utilisateur.
- **Rôles :** `eleve` (15 ans ou plus, ou enfant créé par un parent), `parent`, `professeur`, `moderateur`, `admin`.
- **État :** en production sur Ecole depuis le 2026-11-13. Le site est indexé.
- **Documents :**
  - cahier des charges : https://claude.ai/artifact/La25GRwcXGfBv5ZMV1duMB
  - maquette : https://claude.ai/artifact/C8ovCKXcAM5H1zJNBd4HQF

## Technique
- **Pile :** Flask, psycopg3, Jinja2, gunicorn, PostgreSQL 16. La visio passe par LiveKit (`/etc/livekit`, `livekit.service`).
- **Dépôt :** `~/maisondufrancais`, branche `main`, sur GitHub en privé : `git@github-maisondufrancais:kyrinsas-cmd/maison-du-francais.git` (avec sa propre deploy key).
- **Production :** `/var/www/maisondufrancais/` (dossiers `app/`, `uploads/`, `.env`). Utilisateur système, base et rôle s'appellent tous `maisondufrancais`.
- **Services :** `maisondufrancais-web`, `maisondufrancais-purge.timer`.
- **Mail :** depuis le 2026-12-03, SMTP par le Mailcow de l'utilisateur (`mail.kyrinservices.fr`, port 587), expéditeur `contact@maisondufrancais.fr` (décision explicite de l'utilisateur, qui a lancé lui-même `sudo ./ops/set-mail.sh`). Avant : Resend. DNS (MX, SPF, DKIM, DMARC) déjà en place pour Mailcow, non modifié par ce changement.
- **Outils communs du serveur** (`~/ecole/outils/README.md`, `from outils import …`) : `asr` (reconnaissance vocale), `tts` (synthèse vocale), `mail` (envoi SMTP), `pdf`, `images`, `direct` (直播, cours en direct : moteur LiveKit commun, client sous `/outils/direct/`), `navigateur` (captures d'écran, texte et PDF de pages, Chromium sans écran). Tout reste sur le serveur. Ne pas les recopier dans le site : une amélioration se fait dans la session ecole et profite à tous les sites.
- **Commandes :**
  - déployer : `git pull && … && git commit && git push && ./ops/deploy.sh` ;
  - test de fumée : `./ops/smoke.sh` ;
  - créer un admin : `sudo ./ops/make-admin.sh` (c'est l'utilisateur qui le lance) ;
  - audios des leçons : `ops/tts/`.

## Règles propres au site
- Données des familles réduites au minimum : nom, e-mail, rôle. Jamais de téléphone ni d'adresse.
- Une fiche professeur n'est publiée qu'avec l'accord écrit de la personne, sa photo, ses diplômes et sa présentation en zh et en fr.
- Tous les espaces connectés (admin, professeur, parent, élève) partagent la même mise en page : `templates/admin/layout.html`, `templates/space/layout.html`, `static/admin.css`.
- Code jumeau : **kyrin.fr** est une copie indépendante de ce code. Une correction faite ici ne passe pas toute seule sur kyrin : la signaler à l'utilisateur.
- Les leçons et contenus pédagogiques passent par une relecture d'un professeur avant publication. Rien n'est publié sans validation.
- **Personnages du manuel : le jeu commun KYRIN de 19 personnages** (Erwan, Alice, Alexandre, 糖糖, 果果, Clara, Victor…), qui remplace l'ancien depuis le 2026-11-29 (décision de l'utilisateur). Il est partagé avec kyrin.fr. Référence unique : `~/ecole/教材人物/README.md`. Ne pas en inventer d'autres, ne pas changer âge, sexe, apparence ou liens. Villes : provisoires. Les fiches contiennent des photos de vraies personnes : ne jamais les mettre en ligne.

## En attente (au 2026-11-27)
- 5 tests de niveau attendent l'évaluation d'un professeur (bouton « Compte rendu PDF » dans `/admin/tests/<id>`).
- Relecture des leçons de A1 unité 1 par un professeur.
- Base `maisondufrancais_avant_20261113_230603` (copie d'avant la bascule) : à supprimer une fois que l'utilisateur l'aura confirmé (session ecole).
- La zone DNS contient 2 SPF et 2 DMARC, ce qui est invalide. C'est signalé à l'utilisateur, mais on n'y touche pas sans sa demande.
