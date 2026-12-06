"""Cliente Spotify: autorização OAuth (PKCE), tokens e controle de reprodução."""

import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from leonidas.configuracao.segredos import obter

from . import armazenamento, autenticacao

log = logging.getLogger(__name__)

URL_BASE = "https://api.spotify.com/v1"
HOST_CALLBACK = autenticacao.HOST_CALLBACK
PORTA_CALLBACK = autenticacao.PORTA_CALLBACK
LIMITE_BUSCA = 10  # máximo aceito pelo Spotify em modo de desenvolvimento


class ErroSemDispositivo(autenticacao.ErroSpotify):
    """Não há nenhum dispositivo Spotify disponível para tocar."""


class ErroPremium(autenticacao.ErroSpotify):
    """O comando exige Spotify Premium."""


def _ler_erro(erro: urllib.error.HTTPError) -> tuple[str, str]:
    """Extrai (reason, message) do corpo de erro JSON do Spotify."""
    bruto = erro.read().decode("utf-8", errors="replace")
    try:
        corpo = json.loads(bruto).get("error", {})
    except (ValueError, AttributeError):
        return "", bruto
    if isinstance(corpo, dict):
        return corpo.get("reason", ""), corpo.get("message", "")
    return "", str(corpo)


def _traduzir_erro(erro: urllib.error.HTTPError) -> autenticacao.ErroSpotify:
    """Converte um erro HTTP em uma frase curta, boa para o Piper falar.

    O detalhe técnico vai para o log, não para a fala.
    """
    reason, mensagem = _ler_erro(erro)
    log.warning("Spotify HTTP %s (%s): %s", erro.code, reason, mensagem)

    if reason == "NO_ACTIVE_DEVICE":
        return ErroSemDispositivo("Não há Spotify aberto em nenhum dispositivo.")
    if reason == "PREMIUM_REQUIRED":
        return ErroPremium("Esse comando exige Spotify Premium.")
    if reason == "VOLUME_CONTROL_DISALLOWED":
        return autenticacao.ErroSpotify("Esse dispositivo não aceita controle de volume.")
    if erro.code == 401:
        return autenticacao.ErroSpotify(
            "A autorização do Spotify expirou. Refaça a autenticação."
        )
    if erro.code == 429:
        return autenticacao.ErroSpotify(
            "O Spotify pediu para aguardar. Tente de novo em instantes."
        )
    if erro.code == 403:
        return autenticacao.ErroSpotify("O Spotify recusou o comando.")
    if erro.code == 404:
        return autenticacao.ErroSpotify("Não encontrei isso no Spotify.")
    return autenticacao.ErroSpotify(f"Falha do Spotify (HTTP {erro.code}).")


class SpotifyCliente:
    """Gerencia a autorização, os tokens e os comandos do Spotify."""

    def __init__(self, timeout: float = 10.0):
        self.client_id = obter("spotify_client_id")
        self.timeout = timeout
        self._trava = threading.Lock()

        if not self.client_id:
            raise autenticacao.ErroSpotify(
                "Spotify Client ID não configurado em segredos.toml."
            )

    # ------------------------------------------------------------------
    # Autorização
    # ------------------------------------------------------------------

    def autenticar(self, tempo_limite: int = 180) -> None:
        """Abre o navegador, recebe o callback e salva os tokens."""
        verifier, challenge = autenticacao.gerar_pkce()
        state = autenticacao.gerar_state()

        url = autenticacao.montar_url_autorizacao(
            self.client_id, challenge, state
        )

        resultado = {}

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                partes = urllib.parse.urlparse(handler.path)

                if partes.path != "/callback":
                    handler.send_error(404)
                    return

                try:
                    codigo = autenticacao.validar_callback(
                        urllib.parse.parse_qs(partes.query),
                        state,
                    )
                    resultado["codigo"] = codigo
                    mensagem = "Autorização concluída. Você pode fechar esta janela."
                    status = 200
                except autenticacao.ErroSpotify as erro:
                    resultado["erro"] = erro
                    mensagem = "Falha na autorização. Volte ao terminal do L.E.O."
                    status = 400

                corpo = mensagem.encode("utf-8")
                handler.send_response(status)
                handler.send_header("Content-Type", "text/plain; charset=utf-8")
                handler.send_header("Content-Length", str(len(corpo)))
                handler.end_headers()
                handler.wfile.write(corpo)

            def log_message(self, formato, *args):
                pass

        try:
            servidor = HTTPServer((HOST_CALLBACK, PORTA_CALLBACK), CallbackHandler)
        except OSError as erro:
            raise autenticacao.ErroSpotify(
                f"Não consegui abrir a porta {PORTA_CALLBACK} para o callback: {erro}"
            ) from erro
        servidor.timeout = 1

        try:
            print("Abrindo autorização do Spotify no navegador...")
            if not webbrowser.open(url):
                print(f"Não consegui abrir o navegador. Abra este endereço:\n{url}")
            print(f"Aguardando autorização por até {tempo_limite} segundos...")

            inicio = time.monotonic()
            while not resultado and time.monotonic() - inicio < tempo_limite:
                servidor.handle_request()
        finally:
            servidor.server_close()

        if resultado.get("erro"):
            raise resultado["erro"]

        codigo = resultado.get("codigo")
        if not codigo:
            raise autenticacao.ErroSpotify(
                "Tempo limite excedido aguardando autorização."
            )

        tokens = autenticacao.trocar_codigo(self.client_id, codigo, verifier)
        tokens["obtido_em"] = int(time.time())
        self._salvar_tokens(tokens)

        print("Conta Spotify autorizada e tokens salvos.")

    # ------------------------------------------------------------------
    # Tokens
    # ------------------------------------------------------------------

    @staticmethod
    def _salvar_tokens(tokens: dict) -> None:
        try:
            armazenamento.salvar(tokens)
        except armazenamento.ErroArmazenamentoSpotify as erro:
            raise autenticacao.ErroSpotify(str(erro)) from erro

    @staticmethod
    def _carregar_tokens() -> dict:
        try:
            tokens = armazenamento.carregar()
        except armazenamento.ErroArmazenamentoSpotify as erro:
            raise autenticacao.ErroSpotify(str(erro)) from erro

        if not tokens:
            raise autenticacao.ErroSpotify(
                "Spotify ainda não autorizado. Execute a autenticação primeiro."
            )
        return tokens

    def _renovar(self, refresh_token: str) -> dict:
        """Renova o access token e grava o resultado."""
        novos = autenticacao.renovar_token(self.client_id, refresh_token)

        # O Spotify pode não enviar um refresh_token novo.
        novos.setdefault("refresh_token", refresh_token)
        novos["obtido_em"] = int(time.time())

        self._salvar_tokens(novos)
        return novos

    def _obter_access_token(self, forcar_renovacao: bool = False) -> str:
        """Devolve um token válido, renovando quando preciso."""
        with self._trava:
            tokens = self._carregar_tokens()

            obtido_em = int(tokens.get("obtido_em", 0))
            duracao = int(tokens.get("expires_in", 3600))
            expirado = time.time() >= obtido_em + duracao - 60

            if forcar_renovacao or expirado:
                tokens = self._renovar(tokens["refresh_token"])

            access_token = tokens.get("access_token")
            if not access_token:
                raise autenticacao.ErroSpotify(
                    "Access token ausente. Faça a autenticação novamente."
                )
            return access_token

    # ------------------------------------------------------------------
    # Requisições
    # ------------------------------------------------------------------

    def _enviar(self, metodo: str, url: str, corpo: bytes | None, token: str):
        pedido = urllib.request.Request(
            url,
            data=corpo,
            method=metodo.upper(),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "leonidas",
            },
        )

        with urllib.request.urlopen(pedido, timeout=self.timeout) as resposta:
            bruto = resposta.read()

        if not bruto:
            return None

        # Alguns comandos de player (próxima, anterior...) respondem 200 com um
        # corpo que não é JSON. Se chegou aqui, o HTTP foi de sucesso: não é erro.
        try:
            return json.loads(bruto.decode("utf-8"))
        except ValueError:
            log.debug("Spotify respondeu sem JSON: %r", bruto[:80])
            return None

    def requisitar(
        self,
        metodo: str,
        caminho: str,
        dados: dict | None = None,
        parametros: dict | None = None,
    ):
        """Executa uma requisição autenticada; renova o token uma vez se der 401."""
        url = URL_BASE + "/" + caminho.lstrip("/")
        if parametros:
            url += "?" + urllib.parse.urlencode(parametros)

        corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
        token = self._obter_access_token()

        for tentativa in (1, 2):
            try:
                return self._enviar(metodo, url, corpo, token)
            except urllib.error.HTTPError as erro:
                if erro.code == 401 and tentativa == 1:
                    token = self._obter_access_token(forcar_renovacao=True)
                    continue
                raise _traduzir_erro(erro) from erro
            except (OSError, ValueError) as erro:
                log.warning("Falha de rede no Spotify: %s", erro)
                raise autenticacao.ErroSpotify(
                    "Não consegui falar com o Spotify."
                ) from erro

    # ------------------------------------------------------------------
    # Dispositivos
    # ------------------------------------------------------------------

    def dispositivos(self) -> list:
        """Lista os dispositivos Spotify Connect disponíveis."""
        resposta = self.requisitar("GET", "me/player/devices")
        return resposta.get("devices", []) if resposta else []

    def _ativar_dispositivo(self) -> bool:
        """Transfere a reprodução para um dispositivo, preferindo o computador."""
        lista = [
            d for d in self.dispositivos()
            if d.get("id") and not d.get("is_restricted")
        ]
        if not lista:
            return False

        escolhido = next((d for d in lista if d.get("type") == "Computer"), lista[0])
        self.requisitar(
            "PUT",
            "me/player",
            dados={"device_ids": [escolhido["id"]], "play": False},
        )
        return True

    def _comando_player(self, metodo: str, caminho: str, **kwargs):
        """Comando de reprodução; se não há dispositivo ativo, ativa um e repete."""
        try:
            return self.requisitar(metodo, caminho, **kwargs)
        except ErroSemDispositivo:
            if not self._ativar_dispositivo():
                raise
            time.sleep(0.5)
            return self.requisitar(metodo, caminho, **kwargs)

    # ------------------------------------------------------------------
    # Reprodução
    # ------------------------------------------------------------------

    def tocar(self, uri: str | None = None) -> None:
        """Inicia ou retoma a reprodução (faixa, álbum, artista ou playlist)."""
        dados = None

        if uri:
            if uri.startswith("spotify:track:"):
                dados = {"uris": [uri]}
            elif uri.startswith(
                ("spotify:album:", "spotify:playlist:", "spotify:artist:")
            ):
                dados = {"context_uri": uri}
            else:
                raise autenticacao.ErroSpotify("URI Spotify inválida.")

        self._comando_player("PUT", "me/player/play", dados=dados)

    def pausar(self) -> None:
        """Pausa a reprodução atual."""
        self.requisitar("PUT", "me/player/pause")

    def proxima(self) -> None:
        """Avança para a próxima faixa."""
        self._comando_player("POST", "me/player/next")

    def anterior(self) -> None:
        """Volta para a faixa anterior."""
        self._comando_player("POST", "me/player/previous")

    def definir_volume(self, volume: int) -> None:
        """Define o volume entre 0 e 100."""
        if not 0 <= volume <= 100:
            raise autenticacao.ErroSpotify("O volume deve estar entre 0 e 100.")

        self._comando_player(
            "PUT",
            "me/player/volume",
            parametros={"volume_percent": volume},
        )

    def musica_atual(self) -> dict | None:
        """Retorna os dados da faixa em reprodução (None se não há nenhuma)."""
        return self.requisitar("GET", "me/player/currently-playing")

    def volume_atual(self) -> int | None:
        """Volume do dispositivo ativo (0 a 100). None se não há dispositivo ativo."""
        estado = self.requisitar("GET", "me/player")
        return (estado or {}).get("device", {}).get("volume_percent")

    def descrever_atual(self) -> str | None:
        """Frase curta para falar: "Nome, de Artista". None se nada toca."""
        item = (self.musica_atual() or {}).get("item")
        if not item:
            return None

        artistas = ", ".join(a["name"] for a in item.get("artists", []))
        return f"{item['name']}, de {artistas}" if artistas else item["name"]

    # ------------------------------------------------------------------
    # Busca
    # ------------------------------------------------------------------

    def _buscar(self, consulta: str, tipo: str, limite: int = 5) -> list:
        """Pesquisa no catálogo. tipo: track, album ou artist."""
        resposta = self.requisitar(
            "GET",
            "search",
            parametros={
                "q": consulta,
                "type": tipo,
                "limit": max(1, min(limite, LIMITE_BUSCA)),
            },
        )

        return (resposta or {}).get(f"{tipo}s", {}).get("items", [])

    def _tocar_primeiro(self, consulta: str, tipo: str, sem_resultado: str) -> dict:
        """Pesquisa e toca o primeiro resultado (faixa, álbum ou artista)."""
        resultados = self._buscar(consulta, tipo)

        if not resultados:
            raise autenticacao.ErroSpotify(f"{sem_resultado}: {consulta}")

        item = resultados[0]
        self.tocar(item["uri"])
        return item

    def buscar_faixa(self, consulta: str, limite: int = 5) -> list:
        """Pesquisa faixas no catálogo do Spotify."""
        if not consulta.strip():
            raise autenticacao.ErroSpotify("Informe o nome da música.")

        return self._buscar(consulta, "track", limite)

    def tocar_faixa(self, consulta: str) -> dict:
        """Pesquisa uma música e inicia sua reprodução."""
        if not consulta.strip():
            raise autenticacao.ErroSpotify("Informe o nome da música.")
        return self._tocar_primeiro(
            consulta, "track", "Nenhuma faixa encontrada para"
        )

    def tocar_album(self, consulta: str) -> dict:
        """Pesquisa um álbum e toca do começo."""
        if not consulta.strip():
            raise autenticacao.ErroSpotify("Informe o nome do álbum.")
        return self._tocar_primeiro(consulta, "album", "Nenhum álbum encontrado para")

    def tocar_artista(self, consulta: str) -> dict:
        """Pesquisa um artista ou banda e toca as músicas dele."""
        if not consulta.strip():
            raise autenticacao.ErroSpotify("Informe o nome do artista.")
        return self._tocar_primeiro(
            consulta, "artist", "Nenhum artista encontrado para"
        )