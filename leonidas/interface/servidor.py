"""Servidor local da interface: WebSocket só em 127.0.0.1, com Origin, Host e token.

Informa o estado e a conversa. Um comando digitado só roda se `preparar` o aceitar.
"""
import hmac
import logging
import os
import queue
import threading
from http import HTTPStatus

from leonidas import configuracao
from leonidas.banco import conversas
from leonidas.banco import perguntas as banco_perguntas
from leonidas.interface import cerebro, chave, comandos, config_site, mensagens, painel, reiniciar
from leonidas.interface.estado import OCIOSO

log = logging.getLogger(__name__)

ENDERECO = "127.0.0.1"  # fixo de propósito: a interface nunca fica exposta na rede
ORIGENS_PADRAO = ("https://projeto-leonidas.vercel.app",)
PRAZO_AUTENTICAR_S = 5.0
TAMANHO_MAXIMO = 4096
TAMANHO_MAXIMO_NOTA = 512 * 1024  # só para salvar uma nota
FILA_MAXIMA = 32


def origens_permitidas(ambiente=None) -> tuple[str, ...]:
    """LEONIDAS_INTERFACE_ORIGENS (separadas por vírgula) substitui o padrão."""
    ambiente = os.environ if ambiente is None else ambiente
    texto = ambiente.get("LEONIDAS_INTERFACE_ORIGENS", "")
    pedidas = tuple(o.strip().rstrip("/") for o in texto.split(",") if o.strip())
    return pedidas or ORIGENS_PADRAO


def _colocar(fila: queue.Queue, item) -> None:
    """Nunca bloqueia: com a fila cheia, descarta o mais antigo."""
    while True:
        try:
            fila.put_nowait(item)
            return
        except queue.Full:
            try:
                fila.get_nowait()
            except queue.Empty:
                pass


class Servidor:
    def __init__(self, publicador, porta: int | None = None, origens=None,
                 arquivo_token=None, preparar=comandos.preparar, coletar=painel.coletar,
                 consultar=conversas.pagina, apagar=conversas.apagar_uma,
                 reiniciar=reiniciar.pedir):
        self._publicador = publicador
        self._porta = porta
        self._origens = tuple(origens or origens_permitidas())
        self._arquivo_token = arquivo_token
        self._preparar = preparar
        self._coletar = coletar
        self._consultar = consultar
        self._apagar = apagar
        self._reiniciar = reiniciar
        self._um_comando = threading.Lock()
        self.falar = None  # o assistente entrega a voz, para o botão de teste
        self._token = ""
        self._servidor = None
        self._conexoes = set()
        self._trava = threading.Lock()

    @property
    def porta(self) -> int:
        return self._porta

    def iniciar(self) -> bool:
        """Sobe num fio à parte. Qualquer falha só avisa: a voz segue sem a interface."""
        try:
            from websockets.sync.server import serve  # tardio: a voz não depende dele

            if self._porta is None:
                self._porta = configuracao.atual().valor("interface.porta")
            self._token = chave.obter(self._arquivo_token)
            silencioso = logging.getLogger(f"{__name__}.websockets")
            silencioso.setLevel(logging.CRITICAL)  # recusas não poluem os "últimos erros"
            self._servidor = serve(
                self._atender, ENDERECO, self._porta,
                origins=list(self._origens),
                process_request=self._conferir_host,
                max_size=TAMANHO_MAXIMO_NOTA,
                compression=None,
                logger=silencioso,
            )
            self._porta = self._servidor.socket.getsockname()[1]
            threading.Thread(
                target=self._servidor.serve_forever, name="interface", daemon=True
            ).start()
        except Exception as erro:
            log.warning("Interface desligada: %s", erro)
            return False
        log.info("Interface em ws://%s:%s", ENDERECO, self._porta)
        return True

    def parar(self) -> None:
        if self._servidor is None:
            return
        self._servidor.shutdown()
        self._servidor = None
        with self._trava:
            conexoes = tuple(self._conexoes)
        for conexao in conexoes:
            conexao.close()

    def _conferir_host(self, conexao, pedido):
        # Um site que aponte o próprio domínio para 127.0.0.1 chega com outro Host.
        aceitos = [f"{ENDERECO}:{self._porta}", f"localhost:{self._porta}"]
        hosts = pedido.headers.get_all("Host")
        if len(hosts) != 1 or hosts[0] not in aceitos:
            return conexao.respond(HTTPStatus.FORBIDDEN, "Host recusado.\n")
        return None

    def _autenticado(self, conexao) -> bool:
        try:
            recebido = mensagens.token_recebido(conexao.recv(timeout=PRAZO_AUTENTICAR_S))
        except TimeoutError:
            recebido = None
        return recebido is not None and hmac.compare_digest(
            recebido.encode(), self._token.encode()
        )

    def _atender(self, conexao) -> None:
        from websockets.exceptions import ConnectionClosed

        try:
            if not self._autenticado(conexao):
                conexao.send(mensagens.montar(
                    "erro", codigo="nao_autorizado", mensagem="Token inválido."))
                conexao.close(1008)
                return
            self._conversar(conexao)
        except ConnectionClosed:
            pass

    def _conversar(self, conexao) -> None:
        fila: queue.Queue = queue.Queue(maxsize=FILA_MAXIMA)
        cancelar = self._publicador.assinar(lambda tipo, campos: _colocar(fila, (tipo, campos)))
        with self._trava:
            self._conexoes.add(conexao)
        try:
            conexao.send(mensagens.montar(
                "ola", estado=self._publicador.estado,
                historico=self._publicador.historico()))
            threading.Thread(target=self._enviar, args=(conexao, fila), daemon=True).start()
            for mensagem in conexao:
                self._comando(conexao, mensagem)
        finally:
            cancelar()
            _colocar(fila, None)
            with self._trava:
                self._conexoes.discard(conexao)

    def _comando(self, conexao, mensagem) -> None:
        def recusar(codigo, texto):
            conexao.send(mensagens.montar("erro", codigo=codigo, mensagem=texto))

        if len(mensagem) > TAMANHO_MAXIMO and not mensagens.ler(mensagem, "salvar_nota"):
            return conexao.close(1009)
        if self._escrever_nota(conexao, mensagem):
            return None
        if mensagens.pede_painel(mensagem):
            return conexao.send(mensagens.montar("painel", **self._coletar()))
        if (pedido := mensagens.conversas_pedidas(mensagem)) is not None:
            return self._mandar_conversas(conexao, *pedido)
        if (numero := mensagens.conversa_a_apagar(mensagem)) is not None:
            return self._apagar_conversa(conexao, numero)
        if self._cerebro(conexao, mensagem):
            return None
        if self._configurar(conexao, mensagem):
            return None
        frase = mensagens.comando_recebido(mensagem)
        responder = None if frase is None else self._preparar(frase)
        if responder is None:
            return recusar("nao_permitido", comandos.RECUSA)
        # A voz tem prioridade: comando digitado só entra com o Leo parado.
        if self._publicador.estado != OCIOSO or not self._um_comando.acquire(blocking=False):
            return recusar("ocupado", "O Leo está ocupado. Tente de novo.")
        try:
            self._publicador.conversa(responder, origem="web")(frase)
        finally:
            self._um_comando.release()

    def _mandar_conversas(self, conexao, termo: str, antes_de: int | None) -> None:
        try:
            pagina = self._consultar(termo, antes_de)
        except Exception:
            log.exception("Interface: falha ao consultar as conversas")
            conexao.send(mensagens.montar(
                "erro", codigo="historico", mensagem="Não consegui ler o histórico."))
            return
        # termo e antes_de voltam para o site saber a que busca a resposta pertence.
        conexao.send(mensagens.montar(
            "conversas", termo=termo, antes_de=antes_de, **pagina))

    def _apagar_conversa(self, conexao, numero: int) -> None:
        try:
            self._apagar(numero)
        except Exception:
            log.exception("Interface: falha ao apagar uma conversa")
            conexao.send(mensagens.montar(
                "erro", codigo="historico", mensagem="Não consegui apagar a conversa."))
            return
        # Se já não existia, o resultado para o site é o mesmo: sai da tela.
        balao = self._publicador.esquecer_uma(numero)
        conexao.send(mensagens.montar("conversa_apagada", id=numero, balao=balao))

    def _cerebro(self, conexao, mensagem) -> bool:
        lista = mensagens.ler(mensagem, "notas")
        nota = mensagens.ler(mensagem, "nota")
        grafo = mensagens.ler(mensagem, "grafo")
        if not lista and not nota and not grafo:
            return False
        try:
            if grafo:
                nomes, pares = cerebro.grafo()
                conexao.send(mensagens.montar("grafo", notas=nomes, pares=pares))
            elif lista:
                termo = lista.get("termo", "")
                if isinstance(termo, str):
                    conexao.send(mensagens.montar(
                        "notas", termo=termo, itens=cerebro.listar(termo)))
            elif isinstance(nome := nota.get("nome"), str):
                links, citada_por = cerebro.ligacoes(nome)
                fonte, versao = cerebro.fonte(nome)
                conexao.send(mensagens.montar(
                    "nota", nome=nome, texto=cerebro.abrir(nome),
                    links=links, citada_por=citada_por, fonte=fonte, versao=versao))
        except OSError:
            log.exception("Interface: falha ao ler o cérebro")
            conexao.send(mensagens.montar(
                "erro", codigo="cerebro", mensagem="Não consegui ler as notas."))
        return True

    def _escrever_nota(self, conexao, mensagem) -> bool:
        tipos = ("salvar_nota", "criar_nota", "editor_nota")
        tipo = next((t for t in tipos if mensagens.ler(mensagem, t)), None)
        if tipo is None:
            return False
        dados = mensagens.ler(mensagem, tipo)
        nome, texto, versao = (dados.get(c) for c in ("nome", "texto", "versao"))
        try:
            if not isinstance(nome, str):
                raise cerebro.Recusa("Pedido inválido.")
            if tipo == "criar_nota":
                conexao.send(mensagens.montar("nota_criada", nome=cerebro.criar(nome)))
            elif tipo == "editor_nota":
                cerebro.abrir_no_editor(nome)
            elif isinstance(texto, str) and isinstance(versao, str):
                cerebro.salvar(nome, texto, versao)
                conexao.send(mensagens.montar("nota_salva", nome=nome))
            else:
                raise cerebro.Recusa("Pedido inválido.")
        except cerebro.Recusa as recusa:
            conexao.send(mensagens.montar("erro", codigo="cerebro", mensagem=str(recusa)))
        except (OSError, UnicodeError):
            log.exception("Interface: falha ao escrever no cérebro")
            conexao.send(mensagens.montar(
                "erro", codigo="cerebro", mensagem="Não consegui gravar a nota."))
        return True

    def _configurar(self, conexao, mensagem) -> bool:
        aviso = None
        if mensagens.ler(mensagem, "config"):
            aviso = ""
        elif dados := mensagens.ler(mensagem, "ajustar"):
            aviso = config_site.ajustar(dados.get("chave"), dados.get("valor"))
        elif dados := mensagens.ler(mensagem, "modelo"):
            aviso = config_site.escolher_modelo(dados.get("nome"))
        elif dados := mensagens.ler(mensagem, "cidade"):
            aviso = config_site.escolher_cidade(dados.get("nome"))
        elif mensagens.ler(mensagem, "apagar_historico").get("confirmar") is True:
            banco_perguntas.apagar_historico()
            self._publicador.esquecer()
            aviso = "Histórico apagado."
        elif mensagens.ler(mensagem, "reiniciar").get("confirmar") is True:
            if self._publicador.estado != OCIOSO:
                aviso = "O Leo está ocupado. Tente de novo."
            elif self._reiniciar():
                aviso = "Reiniciando o Leo…"
            else:
                aviso = "Não consegui reiniciar."
        elif mensagens.ler(mensagem, "testar_voz"):
            if self.falar is None or self._publicador.estado != OCIOSO:
                aviso = "O Leo está ocupado."
            else:
                self.falar("Esta é a minha velocidade de fala.")
                aviso = "Teste falado."
        if aviso is None:
            return False
        conexao.send(mensagens.montar("config", aviso=aviso, **config_site.ler()))
        return True

    def _enviar(self, conexao, fila: queue.Queue) -> None:
        from websockets.exceptions import ConnectionClosed

        while (evento := fila.get()) is not None:
            tipo, campos = evento
            try:
                conexao.send(mensagens.montar(tipo, **campos))
            except ConnectionClosed:
                return
