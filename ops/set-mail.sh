#!/usr/bin/env bash
# Configure l'envoi d'e-mails de maisondufrancais.fr, puis envoie un e-mail de test à l'adresse de l'équipe.
# Deux façons : 1) SMTP (votre serveur de messagerie, ex. Mailcow) ; 2) API Resend.
# Usage : sudo ./ops/set-mail.sh
# Mot de passe / clé saisis au clavier (rien ne s'affiche), écrits seulement dans le .env (600). Jamais saisis par un agent.
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Lancer avec sudo" >&2; exit 1; }
SITE=maisondufrancais; FROM_DEFAULT="Maison du français <no-reply@maisondufrancais.fr>"
ENV=/var/www/$SITE/.env
APP=/var/www/$SITE/app
noquote() { [[ "$1" != *"'"* ]] || { echo "Le caractère ' n'est pas accepté ici." >&2; exit 1; }; }
read -rp "Envoi par 1) SMTP (Mailcow…) ou 2) Resend ? [1] : " mode; mode=${mode:-1}
lines=()
if [ "$mode" = 1 ]; then
  read -rp "Serveur SMTP (ex. mail.votredomaine.fr) : " host; [[ "$host" =~ ^[A-Za-z0-9.-]+$ ]] || { echo "Nom de serveur invalide." >&2; exit 1; }
  read -rp "Port [465 = TLS ; 587 = STARTTLS] : " port; port=${port:-465}; [[ "$port" =~ ^(465|587)$ ]] || { echo "Port : 465 ou 587." >&2; exit 1; }
  read -rp "Identifiant (adresse de la boîte d'envoi, ex. no-reply@maisondufrancais.fr) : " user; noquote "$user"
  read -rsp "Mot de passe de cette boîte (ou mot de passe d'application) : " pass; echo; noquote "$pass"
  [ -n "$pass" ] || { echo "Mot de passe vide." >&2; exit 1; }
  lines+=("SMTP_HOST='$host'" "SMTP_PORT='$port'" "SMTP_USER='$user'" "SMTP_PASSWORD='$pass'")
  FROM_DEFAULT="Maison du français <$user>"
elif [ "$mode" = 2 ]; then
  read -rsp "Clé API Resend (commence par re_) : " key; echo
  [[ "$key" == re_* ]] || { echo "Ce n'est pas une clé Resend (elle commence par re_)." >&2; exit 1; }
  noquote "$key"; lines+=("RESEND_API_KEY='$key'")
else
  echo "Choix 1 ou 2." >&2; exit 1
fi
read -rp "Adresse de l'équipe (alertes, notifications, réponses) : " team
[[ "$team" == *@*.* ]] || { echo "Adresse invalide." >&2; exit 1; }; noquote "$team"
read -rp "Expéditeur [$FROM_DEFAULT] : " from; from=${from:-$FROM_DEFAULT}; noquote "$from"
lines+=("TEAM_EMAIL='$team'" "MAIL_FROM='$from'")
tmp=$(mktemp)
grep -v -E '^(RESEND_API_KEY|SMTP_HOST|SMTP_PORT|SMTP_USER|SMTP_PASSWORD|TEAM_EMAIL|MAIL_FROM)=' "$ENV" > "$tmp" || true
printf '%s\n' "${lines[@]}" >> "$tmp"
cat "$tmp" > "$ENV"; rm -f "$tmp"; unset pass key lines
systemctl restart $SITE-web
echo "Configuration enregistrée. Envoi d'un e-mail de test à $team…"
sudo -u $SITE sh -c "cd $APP && ./venv/bin/python mailer.py test"
