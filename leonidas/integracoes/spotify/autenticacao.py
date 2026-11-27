"""Autenticação Spotify OAuth 2.0 com Authorization Code + PKCE."""

import base64
import hashlib
import json
import logging
import secrets
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger(__name__)

URL_AUTORIZACAO = "https://accounts.spotify.com/authorize"
URL_TOKEN = "https://accounts.spotify.com/api/token"

# Fonte única do endereço de callback: o cliente abre o servidor local nele,
# e a mesma URL precisa estar cadastrada no painel do Spotify.
HOST_CALLBACK = "127.0.0.1"
PORTA_CALLBACK = 8888
REDIRECT_URI = f"http://{HOST_CALLBACK}:{PORTA_CALLBACK}/callback"

# Se mudar os escopos, é preciso autenticar de novo para o token novo valer.
ESCOPO = (
    "user-read-playback-state "
    "user-modify-playback-state "
    "user-read-currently-playing "
    "playlist-read-private"
)


class ErroSpotify(Exception):
    """Falha na autenticação ou comunicação com o Spotify."""


def gerar_pkce() -> tuple[str, str]:
    """Gera o verifier e o challenge exigidos pelo OAuth PKCE."""
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def gerar_state() -> str:
    """Gera um identificador aleatório para validar o callback."""
    return secrets.token_urlsafe(32)


def montar_url_autorizacao(
    client_id: str,
    challenge: str,
    state: str,
) -> str:
    """Monta a URL que será aberta para autorizar a conta Spotify."""
    if not client_id.strip():
        raise ErroSpotify("Spotify Client ID não configurado.")

    parametros = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "state": state,
        "scope": ESCOPO,
    }

    return f"{URL_AUTORIZACAO}?{urllib.parse.urlencode(parametros)}"


def validar_callback(
    parametros: dict[str, list[str]],
    state_esperado: str,
) -> str:
    """Valida o retorno do Spotify e extrai o código de autorização."""
    recebido = parametros.get("state", [""])[0]
    if not secrets.compare_digest(
        recebido.encode("utf-8"), state_esperado.encode("utf-8")
    ):
        raise ErroSpotify("State inválido. Autenticação cancelada.")

    if "error" in parametros:
        log.warning("Spotify recusou a autorização: %s", parametros["error"][0])
        raise ErroSpotify("Autorização recusada pelo Spotify.")

    codigo = parametros.get("code", [None])[0]
    if not codigo:
        raise ErroSpotify("Código de autorização não recebido.")

    return codigo


def _traduzir_erro_token(erro: urllib.error.HTTPError) -> ErroSpotify:
    """Converte um erro HTTP do endpoint de token em mensagem curta."""
    bruto = erro.read().decode("utf-8", errors="replace")
    try:
        tipo = json.loads(bruto).get("error", "")
    except (ValueError, AttributeError):
        tipo = ""

    log.warning("Spotify token HTTP %s (%s): %s", erro.code, tipo, bruto)

    if tipo == "invalid_grant":
        return ErroSpotify(
            "A autorização do Spotify expirou. Refaça a autenticação."
        )
    if tipo == "invalid_client":
        return ErroSpotify("Client ID do Spotify inválido.")
    return ErroSpotify(f"O Spotify recusou a autenticação (HTTP {erro.code}).")


def _postar_formulario(url: str, dados: dict, timeout: float = 10.0) -> dict:
    """Envia formulário para a API e interpreta a resposta JSON."""
    corpo = urllib.parse.urlencode(dados).encode("utf-8")
    pedido = urllib.request.Request(
        url,
        data=corpo,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "leonidas",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        raise _traduzir_erro_token(erro) from erro
    except (OSError, ValueError) as erro:
        log.warning("Falha de rede na autenticação Spotify: %s", erro)
        raise ErroSpotify("Não consegui falar com o Spotify.") from erro


def trocar_codigo(
    client_id: str,
    codigo: str,
    verifier: str,
    postar=_postar_formulario,
) -> dict:
    """Troca o código OAuth por access_token e refresh_token."""
    if not client_id or not codigo or not verifier:
        raise ErroSpotify("Dados incompletos para concluir a autenticação.")

    resposta = postar(
        URL_TOKEN,
        {
            "client_id": client_id,
            "grant_type": "authorization_code",
            "code": codigo,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": verifier,
        },
    )

    if not resposta.get("access_token") or not resposta.get("refresh_token"):
        raise ErroSpotify("Resposta do Spotify não contém os tokens esperados.")

    return resposta


def renovar_token(
    client_id: str,
    refresh_token: str,
    postar=_postar_formulario,
) -> dict:
    """Solicita um novo access_token usando o refresh_token."""
    if not client_id or not refresh_token:
        raise ErroSpotify("Client ID ou refresh token ausente.")

    resposta = postar(
        URL_TOKEN,
        {
            "client_id": client_id,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
    )

    if not resposta.get("access_token"):
        raise ErroSpotify("Spotify não retornou um novo access token.")

    return resposta