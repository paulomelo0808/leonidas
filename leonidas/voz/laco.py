"""Laço de voz: ouvir, transcrever, processar e falar, sem escutar enquanto fala."""
import re
from itertools import islice

from leonidas.encerrar import Encerrar
from leonidas.voz.limpeza import limpar_transcricao, sem_emoji
from leonidas.voz.pronuncia import preparar_pronuncia

DESCARTE_S = 0.5
LIMITE_FALA = 300
AVISO_CORTE = "O resto está na tela."


def limitar_para_fala(texto: str, limite: int = LIMITE_FALA) -> str:
    """Corta em fim de frase, para resposta longa não virar fala longa."""
    if len(texto) <= limite:
        return texto
    escolhidas: list[str] = []
    tamanho = 0
    for frase in re.split(r"(?<=[.!?])\s+", texto):
        if tamanho + len(frase) + 1 > limite:
            break
        escolhidas.append(frase)
        tamanho += len(frase) + 1
    if not escolhidas:  # a primeira frase já passa do limite: corta na última palavra inteira
        corte = texto[:limite].rsplit(" ", 1)[0].rstrip(",;:")
        escolhidas = [corte + "."]
    return " ".join([*escolhidas, AVISO_CORTE])


def limpar_para_fala(texto: str) -> str:
    """Tira o que o Piper leria em voz alta (markdown, %, listas) e pontua as linhas."""
    texto = sem_emoji(texto)
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)
    texto = preparar_pronuncia(texto)
    texto = re.sub(r"[*_`#>]+", "", texto)
    texto = re.sub(r"^[ \t]*[-•][ \t]+", "", texto, flags=re.M)
    texto = texto.replace("%", " por cento")
    linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]
    falado = " ".join(
        linha if linha[-1] in ".!?:;" else linha + "." for linha in linhas
    )
    return limitar_para_fala(falado)


def executar_ciclo(ouvir, transcrever, processar, falar) -> bool:
    """Um ciclo completo. Devolve False quando o assistente deve desligar."""
    pcm = ouvir()
    if pcm is None:
        return True
    texto = limpar_transcricao(transcrever(pcm))
    if not texto:
        return True
    print(f"Ouvi: {texto}")
    try:
        resposta = processar(texto)
    except Encerrar as despedida:
        falar(limpar_para_fala(str(despedida)))
        return False
    print(f"Respondi: {resposta}")
    falar(limpar_para_fala(resposta))
    return True


def rodar(ouvir, transcrever, processar, falar) -> None:
    while executar_ciclo(ouvir, transcrever, processar, falar):
        pass


def main() -> None:
    from leonidas import despacho
    from leonidas import persistencia
    from leonidas.voz import microfone
    from leonidas.voz.calibracao import calibrar
    from leonidas.voz.detector import ParametrosFala
    from leonidas.voz.dica import dica_dos_apps
    from leonidas.voz.falar import Falador
    from leonidas.voz.gravacao import gravar_frase
    from leonidas.voz.transcrever import Transcritor

    dica = dica_dos_apps()

    falador = Falador()
    transcritor = Transcritor()
    print("Carregando voz e Whisper...")
    falador.falar("Iniciando.")
    transcritor.transcrever(bytes(2 * microfone.TAXA_AUDIO), dica)

    print("Fique em silêncio por 2,5 segundos...")
    with microfone.capturar() as blocos:
        limiar = calibrar(blocos, microfone.CHUNK_S)
    print(f"Limiar de voz: {limiar:.0f}.")
    parametros = ParametrosFala(limiar=limiar, chunk_s=microfone.CHUNK_S)

    def ouvir():
        with microfone.capturar() as blocos:
            for _ in islice(blocos, round(DESCARTE_S / microfone.CHUNK_S)):
                pass
            return gravar_frase(blocos, parametros)

    falador.falar("Pronto.")
    print("Pronto. Fale (Ctrl+C para sair).")
    try:
        rodar(
            ouvir,
            lambda pcm: transcritor.transcrever(pcm, dica),
            lambda texto: despacho.processar(texto, por_voz=True),
            falador.falar,
        )
    except KeyboardInterrupt:
        print("\nEncerrado.")


if __name__ == "__main__":
    main()
