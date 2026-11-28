"""Client du service de transcription commun du serveur Ecole (voir ~/ecole/asr/README.md).

Rien n'est envoyé hors du serveur : l'audio part par un socket unix local vers le service « asr ».
Bibliothèque standard seulement (aucune dépendance à installer dans le site).
Copie identique dans chaque site (app/asr.py) ; la version de référence est ~/ecole/asr/asr.py.

    import asr
    asr.transcribe("/chemin/enregistrement.webm", lang="zh")   # → texte reconnu ("" si rien)
    asr.transcribe_full(path, lang="fr")                        # → dict : text, duration, segments, words (avec confiance p)
    asr.available()                                             # → True si le service répond
"""
import http.client, json, os, socket

SOCK = os.environ.get("ASR_SOCKET", "/run/asr/asr.sock")


class _Conn(http.client.HTTPConnection):
    def __init__(self, timeout):
        super().__init__("localhost", timeout=timeout)

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(SOCK)
        self.sock = s


class ASRError(RuntimeError):
    pass


def _call(method, path, body=None, timeout=10):
    c = _Conn(timeout)
    try:
        c.request(method, path, body=body, headers={"Content-Type": "application/octet-stream"} if body else {})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
    except (OSError, ValueError, http.client.HTTPException) as e:
        raise ASRError(f"service de transcription indisponible ({e})") from e
    finally:
        c.close()
    if r.status != 200:
        raise ASRError(data.get("error") or f"erreur {r.status}")
    return data


def available():
    try:
        return bool(_call("GET", "/health", timeout=3).get("ok"))
    except ASRError:
        return False


def transcribe_full(path, lang=None, timeout=600):
    with open(path, "rb") as f:
        data = f.read()
    q = f"?lang={lang}" if lang else ""
    return _call("POST", "/transcribe" + q, body=data, timeout=timeout)


def transcribe(path, lang="zh", timeout=600):
    """Texte reconnu dans le fichier audio (chaîne vide si rien de compris). Lève ASRError si le service ne répond pas."""
    return transcribe_full(path, lang, timeout).get("text", "")
