"""O que a interface acompanha: o estado do Leo e a conversa desde que ele ligou."""
import logging
import threading
from collections import deque
from datetime import datetime

from leonidas.encerrar import Encerrar

log = logging.getLogger(__name__)

OCIOSO = "ocioso"
OUVINDO = "ouvindo"
PROCESSANDO = "processando"
FALANDO = "falando"

HISTORICO_MAXIMO = 50  # o que o balão mostra; o resto fica na aba Histórico
TEXTO_MAXIMO = 4000

# Os nomes do display que viram estado. As expressões do rosto (feliz, confuso)
# não mudam o que o Leo está fazendo, então ficam de fora.
_DO_DISPLAY = {
    "neutro": OCIOSO,
    "ouvindo": OUVINDO,
    "pensando": PROCESSANDO,
    "falando": FALANDO,
}


class Publicador:
    """Guarda o estado e a conversa, e avisa os assinantes: assinante(tipo, campos).

    O assinante roda no mesmo fio da voz: ele não pode bloquear.
    """

    def __init__(self, guardar=None, anteriores=()):
        self._guardar = guardar  # guardar(origem, pedido, resposta); None = não grava
        self._estado = OCIOSO
        self._assinantes = []
        self._historico = deque(maxlen=HISTORICO_MAXIMO)
        self._ultimo_id = 0
        # Conversas de antes de reiniciar: dicts com banco, momento, origem, pedido, resposta.
        for anterior in anteriores:
            self._ultimo_id += 1
            self._historico.append({
                "id": self._ultimo_id, "banco": anterior["id"],
                "ts": datetime.fromtimestamp(anterior["momento"]).astimezone()
                              .isoformat(timespec="seconds"),
                "origem": anterior["origem"], "texto": anterior["pedido"],
                "resposta": anterior["resposta"],
            })
        self._trava = threading.Lock()

    @property
    def estado(self) -> str:
        return self._estado

    def assinar(self, assinante):
        """Devolve uma função que cancela a assinatura."""
        with self._trava:
            self._assinantes.append(assinante)

        def cancelar():
            with self._trava:
                if assinante in self._assinantes:
                    self._assinantes.remove(assinante)

        return cancelar

    def historico(self) -> list[dict]:
        with self._trava:
            return [dict(item) for item in self._historico]

    def esquecer(self) -> None:
        with self._trava:
            self._historico.clear()

    def publicar(self, estado: str) -> None:
        with self._trava:
            if estado == self._estado:
                return
            self._estado = estado
        self._avisar("estado", {"estado": estado})

    def conversa(self, processar, origem: str = "voz"):
        """Envolve `processar`: registra o que foi pedido e o que o Leo respondeu."""
        def envolvida(texto):
            numero = self._ouviu(texto, origem)
            try:
                resposta = processar(texto)
            except Encerrar as despedida:
                self._respondeu(numero, str(despedida))
                self._persistir(numero, origem, texto, str(despedida))
                raise
            self._respondeu(numero, str(resposta))
            self._persistir(numero, origem, texto, str(resposta))
            return resposta

        return envolvida

    def esquecer_uma(self, banco: int) -> int | None:
        """Tira do balão a conversa apagada do banco. Devolve o id dela no balão."""
        with self._trava:
            for item in self._historico:
                if item.get("banco") == banco:
                    self._historico.remove(item)
                    return item["id"]
        return None

    def _persistir(self, numero: int, origem: str, pedido: str, resposta: str) -> None:
        if self._guardar is None:
            return
        try:
            banco = self._guardar(origem, pedido[:TEXTO_MAXIMO], resposta[:TEXTO_MAXIMO])
            with self._trava:
                for item in self._historico:
                    if item["id"] == numero:
                        item["banco"] = banco
        except Exception:  # o banco nunca derruba a voz
            log.exception("Falha ao guardar a conversa")

    def _ouviu(self, texto: str, origem: str) -> int:
        with self._trava:
            self._ultimo_id += 1
            item = {
                "id": self._ultimo_id,
                "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                "origem": origem,
                "texto": texto[:TEXTO_MAXIMO],
                "resposta": None,
            }
            self._historico.append(item)
        self._avisar("transcricao", {k: item[k] for k in ("id", "origem", "texto")})
        return item["id"]

    def _respondeu(self, numero: int, resposta: str) -> None:
        resposta = resposta[:TEXTO_MAXIMO]
        with self._trava:
            for item in self._historico:
                if item["id"] == numero:
                    item["resposta"] = resposta
        self._avisar("resposta", {"id": numero, "texto": resposta})

    def _avisar(self, tipo: str, campos: dict) -> None:
        with self._trava:
            assinantes = tuple(self._assinantes)
        for assinante in assinantes:
            try:
                assinante(tipo, campos)
            except Exception:  # a interface nunca derruba a voz
                log.exception("Interface: falha ao avisar %s", tipo)


class DisplayComEstado:
    """O display de sempre, que também publica o estado para a interface."""

    def __init__(self, display, publicador: Publicador):
        self._display = display
        self._publicador = publicador

    def estado(self, nome):
        if nome in _DO_DISPLAY:
            self._publicador.publicar(_DO_DISPLAY[nome])
        self._display.estado(nome)

    def __getattr__(self, nome):
        return getattr(self._display, nome)
