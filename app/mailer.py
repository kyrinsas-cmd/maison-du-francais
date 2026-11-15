"""Envoi d'e-mails : par SMTP (serveur de messagerie de l'utilisateur, ex. Mailcow) si SMTP_HOST est défini, sinon par l'API Resend.

Configuration dans le .env (écrite par ops/set-mail.sh, jamais par un agent) :
  SMTP_HOST, SMTP_PORT (465 = TLS direct, 587 = STARTTLS), SMTP_USER, SMTP_PASSWORD   boîte d'envoi (ex. no-reply@…)
  RESEND_API_KEY  clé API Resend limitée au domaine maisondufrancais.fr
  MAIL_FROM       expéditeur, ex. « Maison du français <no-reply@maisondufrancais.fr> »
  TEAM_EMAIL      adresse de l'équipe : alertes et notifications, et adresse de réponse des e-mails envoyés

MAIL_DISABLED=1 (variable d'environnement, utilisée par les tests) coupe tout envoi.
Sans clé, rien n'est envoyé : le sujet est écrit dans le journal, le site continue de fonctionner.
Les notifications à l'équipe ne contiennent pas de données personnelles : seulement un lien vers l'admin.
Jamais d'e-mail aux familles (leurs données restent en Chine).
"""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

log = logging.getLogger("mailer")


def _cfg():
    return os.environ.get("RESEND_API_KEY"), os.environ.get("MAIL_FROM", "Maison du français <no-reply@maisondufrancais.fr>"), os.environ.get("TEAM_EMAIL")


def configured():
    key, _, _ = _cfg()
    return bool(key or os.environ.get("SMTP_HOST"))


def _smtp(sender, to, subject, text, reply_to):
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 465)
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = sender, to, subject
    if reply_to:
        m["Reply-To"] = reply_to
    m["Date"] = formatdate(localtime=True)
    m["Message-ID"] = make_msgid(domain=parseaddr(sender)[1].rpartition("@")[2] or None)
    m.set_content(text)
    ctx = ssl.create_default_context()           # certificat du serveur vérifié
    if port == 465:
        s = smtplib.SMTP_SSL(host, port, timeout=15, context=ctx)
    else:
        s = smtplib.SMTP(host, port, timeout=15)
        s.starttls(context=ctx)
    with s:
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        s.send_message(m)


def send(to, subject, text, reply_to=None):
    """Envoie un e-mail texte. Renvoie True si le serveur SMTP (ou Resend) l'a accepté."""
    key, sender, team = _cfg()
    if not to:
        return False
    if to.endswith("@example.test") or os.environ.get("MAIL_DISABLED") == "1":  # tests e2e : jamais d'envoi réel
        log.info("e-mail de test non envoyé : %s", subject)
        return False
    reply_to = reply_to or team
    if os.environ.get("SMTP_HOST"):
        try:
            _smtp(sender, to, subject, text, reply_to)
            return True
        except Exception as e:
            log.error("échec d'envoi SMTP (%s) : %s", subject, e)
            return False
    if not key:
        log.warning("ni SMTP_HOST ni RESEND_API_KEY, e-mail non envoyé : %s", subject)
        return False
    try:
        import httpx
        r = httpx.post("https://api.resend.com/emails", timeout=10, headers={"Authorization": f"Bearer {key}"},
                       json={"from": sender, "to": [to], "subject": subject, "text": text, **({"reply_to": [reply_to]} if reply_to else {})})
        r.raise_for_status()
        return True
    except Exception as e:
        log.error("échec d'envoi (%s) : %s", subject, e)
        return False


def notify_team(subject, text):
    _, _, team = _cfg()
    if not team:
        log.warning("TEAM_EMAIL absente, notification non envoyée : %s", subject)
        return False
    return send(team, subject, text)


SIGN = "\n\n—\nMaison du français · 法语之家\nhttps://maisondufrancais.fr"


if __name__ == "__main__":
    # Test : python mailer.py test  → envoie un e-mail à TEAM_EMAIL
    import sys

    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    logging.basicConfig(level=logging.INFO)
    if sys.argv[1:] == ["test"]:
        ok = notify_team("Test d'envoi — maisondufrancais.fr", "Si vous lisez ce message, l'envoi d'e-mails du site fonctionne." + SIGN)
        print("envoyé" if ok else "ÉCHEC : voir le message ci-dessus")
        sys.exit(0 if ok else 1)
    print("Usage : python mailer.py test")
