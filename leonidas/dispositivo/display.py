"""Display físico do Leo (ESP32): rosto no OLED e dados no TFT, por USB serial."""
import glob
import logging
import threading
import time
import unicodedata

try:
    import serial
except ImportError:  # sem pyserial o display fica desligado, o Leo segue normal
    serial = None

log = logging.getLogger(__name__)

ESTADOS = {"neutro", "ouvindo", "pensando", "falando", "dormindo", "feliz", "confuso"}
BAUD = 115200
ESPERA_BOOT_S = 2.0          # o ESP32 reinicia quando a porta abre
INTERVALO_RECONEXAO_S = 10.0
MAX_TITULO = 25              # TFT 160x128, fonte tamanho 2
MAX_TEXTO = 300


def limpar(texto, limite):
    """ASCII puro, sem '|' nem quebra de linha, no tamanho que cabe na tela."""
    ascii_ = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    ascii_ = ascii_.replace("|", " ").replace("\r", " ").replace("\n", " ")
    return " ".join(ascii_.split())[:limite]


def achar_porta():
    for padrao in ("/dev/serial/by-id/*", "/dev/ttyUSB*", "/dev/ttyACM*"):
        achadas = sorted(glob.glob(padrao))
        if achadas:
            return achadas[0]
    return None


def _abrir_serial(caminho):
    if serial is None:
        raise RuntimeError("pyserial não instalado")
    return serial.Serial(caminho, BAUD, timeout=0.2, write_timeout=1)


class Display:
    """Nunca levanta exceção: se o ESP32 não estiver lá, os comandos são ignorados."""

    def __init__(self, porta=None, abrir=_abrir_serial,
                 dormir=time.sleep, relogio=time.monotonic):
        self._porta_pedida = porta
        self._abrir = abrir
        self._dormir = dormir
        self._relogio = relogio
        self._porta = None
        self._trava = threading.Lock()
        self._proxima_tentativa = 0.0
        self._avisado = False

    def conectar(self):
        with self._trava:
            return self._conectar()

    def estado(self, nome):
        if nome not in ESTADOS:
            return
        with self._trava:
            self._enviar(f"E:{nome}")

    def tela(self, titulo, texto):
        with self._trava:
            self._enviar(f"T:{limpar(titulo, MAX_TITULO)}|{limpar(texto, MAX_TEXTO)}")

    def repouso(self, data, hora, temp):
        with self._trava:
            self._enviar(f"R:{limpar(data, 12)}|{limpar(hora, 5)}|{limpar(temp, 4)}")

    def fechar(self):
        with self._trava:
            self._desconectar()

    def _conectar(self):
        if self._porta is not None:
            return True
        if self._relogio() < self._proxima_tentativa:
            return False
        self._proxima_tentativa = self._relogio() + INTERVALO_RECONEXAO_S
        caminho = self._porta_pedida or achar_porta()
        if not caminho:
            self._avisar("Display: nenhuma porta serial encontrada")
            return False
        try:
            self._porta = self._abrir(caminho)
        except Exception as erro:  # ocupada, sem permissão, sem pyserial
            self._avisar(f"Display: não abriu {caminho} ({erro})")
            return False
        self._dormir(ESPERA_BOOT_S)
        self._avisado = False
        log.info("Display conectado em %s", caminho)
        return True

    def _enviar(self, linha):
        if not self._conectar():
            return False
        try:
            self._porta.write((linha + "\n").encode("ascii"))
            if self._porta.in_waiting:  # descarta os "OK" do ESP32
                self._porta.read(self._porta.in_waiting)
            return True
        except Exception as erro:
            log.warning("Display: falha ao escrever (%s)", erro)
            self._desconectar()
            return False

    def _avisar(self, mensagem):
        (log.info if self._avisado else log.warning)(mensagem)
        self._avisado = True

    def _desconectar(self):
        porta, self._porta = self._porta, None
        if porta is not None:
            try:
                porta.close()
            except Exception:
                pass

def com_estado(display, nome, funcao):
    """Muda o estado do display antes de executar a função."""
    def envolvida(*args, **kwargs):
        display.estado(nome)
        return funcao(*args, **kwargs)

    return envolvida


def com_conversa(display, funcao):
    """Mostra o que o Leo entendeu no título e a resposta no corpo do TFT."""
    def envolvida(texto):
        titulo = f"> {texto}"
        display.tela(titulo, "Pensando...")
        try:
            resposta = funcao(texto)
        except Exception as erro:  # inclui Encerrar (a despedida vai para a tela)
            display.tela(titulo, str(erro))
            raise
        display.tela(titulo, str(resposta))
        return resposta
    return envolvida

def falar_com_rosto(display, falar, reacao):
    """Rosto em 'falando' durante a fala; ao terminar, mostra a expressão de reacao()."""
    def envolvida(texto):
        display.estado("falando")
        falar(texto)
        expressao = reacao()
        if expressao:
            display.estado(expressao)
    return envolvida