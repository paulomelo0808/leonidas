"""Estado do Leo para a interface: ocioso, ouvindo, processando ou falando."""
import logging
import threading

log = logging.getLogger(__name__)

OCIOSO = "ocioso"
OUVINDO = "ouvindo"
PROCESSANDO = "processando"
FALANDO = "falando"

# Os nomes do display que viram estado. As expressões do rosto (feliz, confuso)
# não mudam o que o Leo está fazendo, então ficam de fora.
_DO_DISPLAY = {
    "neutro": OCIOSO,
    "ouvindo": OUVINDO,
    "pensando": PROCESSANDO,
    "falando": FALANDO,
}


class Publicador:
    """Guarda o estado atual e avisa os assinantes quando ele muda.

    O assinante roda no mesmo fio da voz: ele não pode bloquear.
    """

    def __init__(self):
        self._estado = OCIOSO
        self._assinantes = []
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

    def publicar(self, estado: str) -> None:
        with self._trava:
            if estado == self._estado:
                return
            self._estado = estado
            assinantes = tuple(self._assinantes)
        for assinante in assinantes:
            try:
                assinante(estado)
            except Exception:  # a interface nunca derruba a voz
                log.exception("Interface: falha ao avisar o estado %s", estado)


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
