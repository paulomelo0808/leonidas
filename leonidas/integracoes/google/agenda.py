"""Agenda do Google, só de leitura, com login próprio (funciona sem o navegador).

Título de evento é dado: aparece na resposta falada e nunca vira comando.
A rede é injetada, para os testes não saírem da máquina.
"""
import base64
import hashlib
import json
import logging
import os
import secrets
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from leonidas.configuracao import segredos

log = logging.getLogger(__name__)

URL_AUTORIZACAO = "https://accounts.google.com/o/oauth2/v2/auth"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_EVENTOS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
ESCOPO = "https://www.googleapis.com/auth/calendar.events.readonly"
ARQUIVO_TOKEN = Path.home() / ".local" / "share" / "leonidas" / "google_token.json"
TITULO_MAXIMO = 80
EVENTOS_FALADOS = 8


class ErroAgenda(Exception):
    """A mensagem é uma frase curta, boa para o Leo falar."""


def _credenciais() -> tuple[str, str]:
    identificador = segredos.obter("google_client_id")
    segredo = segredos.obter("google_client_secret")
    if not identificador or not segredo:
        raise ErroAgenda("Não tenho o cadastro do Google configurado ainda.")
    return identificador, segredo


def _pedir(pedido: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        corpo = erro.read().decode("utf-8", errors="replace")
        log.warning("Google HTTP %s: %s", erro.code, corpo)
        if "invalid_grant" in corpo:
            raise ErroAgenda("Não tenho mais acesso à sua agenda. Autorize de novo.") from erro
        raise ErroAgenda("Não consegui ler a agenda no Google.") from erro
    except (OSError, ValueError) as erro:
        log.warning("Falha de rede com o Google: %s", erro)
        raise ErroAgenda("Não consegui falar com o Google agora.") from erro


def _postar(dados: dict) -> dict:
    return _pedir(urllib.request.Request(
        URL_TOKEN, data=urllib.parse.urlencode(dados).encode(), method="POST"))


def _buscar(token: str, parametros: dict) -> dict:
    return _pedir(urllib.request.Request(
        f"{URL_EVENTOS}?{urllib.parse.urlencode(parametros)}",
        headers={"Authorization": f"Bearer {token}"}))


# ---------- autorização ----------

def salvar_token(refresh_token: str, arquivo: Path = ARQUIVO_TOKEN) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    descritor, temporario = tempfile.mkstemp(dir=arquivo.parent)  # já nasce 0600
    with os.fdopen(descritor, "w", encoding="utf-8") as aberto:
        json.dump({"refresh_token": refresh_token}, aberto)
    os.replace(temporario, arquivo)


def carregar_token(arquivo: Path = ARQUIVO_TOKEN) -> str:
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))["refresh_token"]
    except FileNotFoundError:
        raise ErroAgenda("Não conectei sua agenda ainda.") from None
    except (OSError, ValueError, KeyError, TypeError) as erro:
        log.warning("Token do Google ilegível: %s", erro)
        raise ErroAgenda("Não consegui ler o acesso à agenda. Autorize de novo.") from erro


def url_autorizacao(identificador: str, retorno: str, estado: str, verificador: str) -> str:
    desafio = base64.urlsafe_b64encode(
        hashlib.sha256(verificador.encode("ascii")).digest()).rstrip(b"=").decode()
    return f"{URL_AUTORIZACAO}?" + urllib.parse.urlencode({
        "client_id": identificador, "redirect_uri": retorno, "response_type": "code",
        "scope": ESCOPO, "access_type": "offline", "prompt": "consent", "state": estado,
        "code_challenge": desafio, "code_challenge_method": "S256",
    })


def autenticar(tempo_limite: float = 180, abrir=webbrowser.open, postar=_postar) -> None:
    """Abre o navegador, recebe o retorno em 127.0.0.1 e guarda o acesso."""
    identificador, segredo = _credenciais()
    estado, verificador = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    recebido = {}

    class Retorno(BaseHTTPRequestHandler):
        def do_GET(self):
            consulta = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            # Só vale o retorno com o nosso `state`; o resto é ignorado.
            certo = secrets.compare_digest(
                consulta.get("state", [""])[0].encode(), estado.encode())
            if certo:
                recebido["codigo"] = consulta.get("code", [""])[0]
            self.send_response(200 if certo else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(("Pronto. Pode fechar esta janela." if certo
                              else "Pedido recusado.").encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Retorno) as servidor:
        retorno = f"http://127.0.0.1:{servidor.server_port}"
        url = url_autorizacao(identificador, retorno, estado, verificador)
        print(f"Se o navegador não abrir, acesse:\n{url}")
        abrir(url)
        servidor.timeout = 1
        fim = datetime.now() + timedelta(seconds=tempo_limite)
        while "codigo" not in recebido and datetime.now() < fim:
            servidor.handle_request()

    if not recebido.get("codigo"):
        raise ErroAgenda("Não recebi a autorização do Google.")
    resposta = postar({
        "client_id": identificador, "client_secret": segredo, "code": recebido["codigo"],
        "code_verifier": verificador, "redirect_uri": retorno,
        "grant_type": "authorization_code",
    })
    if not resposta.get("refresh_token"):
        raise ErroAgenda("Não recebi o acesso permanente do Google.")
    salvar_token(resposta["refresh_token"])


# ---------- leitura ----------

def eventos(dia: int, buscar=_buscar, postar=_postar, agora=None,
            arquivo: Path = ARQUIVO_TOKEN) -> list[dict]:
    """Eventos da agenda principal. dia: 0 = hoje, 1 = amanhã."""
    identificador, segredo = _credenciais()
    token = postar({
        "client_id": identificador, "client_secret": segredo,
        "refresh_token": carregar_token(arquivo), "grant_type": "refresh_token",
    }).get("access_token")
    if not token:
        raise ErroAgenda("Não consegui ler a agenda no Google.")
    hoje = (agora or datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0)
    inicio = hoje + timedelta(days=dia)
    resposta = buscar(token, {
        "timeMin": inicio.astimezone().isoformat(),
        "timeMax": (inicio + timedelta(days=1)).astimezone().isoformat(),
        "singleEvents": "true", "orderBy": "startTime", "maxResults": 50,
    })
    return [e for e in resposta.get("items", []) if _vale(e)]


def _vale(evento: dict) -> bool:
    if evento.get("status") == "cancelled":
        return False
    return not any(p.get("self") and p.get("responseStatus") == "declined"
                   for p in evento.get("attendees", []))


def _titulo(evento: dict) -> str:
    # Sem caracteres de controle ou invisíveis, numa linha só e curto.
    bruto = str(evento.get("summary", ""))
    limpo = "".join(" " if unicodedata.category(c).startswith("C") else c for c in bruto)
    return " ".join(limpo.split())[:TITULO_MAXIMO].rstrip(" .;,") or "sem título"


def _quando(evento: dict) -> str:
    horario = evento.get("start", {}).get("dateTime")
    if not horario:
        return "o dia todo"
    momento = datetime.fromisoformat(horario).astimezone()
    hora, minuto = momento.hour, momento.minute
    if minuto:
        return f"às {hora} e {minuto:02d}"
    if hora in (0, 12):
        return "à meia-noite" if hora == 0 else "ao meio-dia"
    return "à 1 hora" if hora == 1 else f"às {hora} horas"


def falar(lista: list[dict], rotulo: str) -> str:
    if not lista:
        return f"Você não tem compromissos {rotulo}."
    total = len(lista)
    partes = [f"{_quando(e)}, {_titulo(e)}" for e in lista[:EVENTOS_FALADOS]]
    if total > EVENTOS_FALADOS:
        partes.append(f"e mais {total - EVENTOS_FALADOS}")
    nome = "compromisso" if total == 1 else "compromissos"
    return f"{rotulo.capitalize()} você tem {total} {nome}: {'; '.join(partes)}."
