"""Assistente de voz completo: espera "Ei Léo", ouve o comando e responde por voz."""
from itertools import islice

from leonidas.voz.laco import DESCARTE_S
from leonidas.voz.sessao import rodar_com_ativacao

ESPERA_COMANDO_S = 8.0  # quanto esperar a fala de um comando antes de voltar a dormir
DESCARTE_ESPERA_BLOCOS = 6  # picos do arecord ao abrir, na espera da wake word


def main() -> None:
    from leonidas import despacho
    from leonidas.voz import microfone
    from leonidas.voz.acordar import aguardar_ativacao, criar_predizer, esvaziar
    from leonidas.voz.calibracao import calibrar
    from leonidas.voz.detector import ParametrosFala
    from leonidas.voz.falar import Falador
    from leonidas.voz.gravacao import gravar_frase
    from leonidas.voz.transcrever import DICA_PADRAO, Transcritor

    falador = Falador()
    transcritor = Transcritor()
    print("Carregando voz, Whisper e wake word...")
    falador.falar("Iniciando.")
    transcritor.transcrever(bytes(2 * microfone.TAXA_AUDIO), DICA_PADRAO)
    prever = criar_predizer()

    print("Fique em silêncio por 2,5 segundos...")
    with microfone.capturar() as blocos:
        limiar = calibrar(blocos, microfone.CHUNK_S)
    print(f"Limiar de voz: {limiar:.0f}.")
    parametros = ParametrosFala(
        limiar=limiar, chunk_s=microfone.CHUNK_S, espera_s=ESPERA_COMANDO_S
    )

    def aguardar():
        esvaziar(prever)
        with microfone.capturar(chunk_s=0.08) as blocos:
            for _ in islice(blocos, DESCARTE_ESPERA_BLOCOS):
                pass
            nota = aguardar_ativacao(blocos, prever)
        print(f"Ativado (nota {nota:.2f}).")

    def ouvir():
        with microfone.capturar() as blocos:
            for _ in islice(blocos, round(DESCARTE_S / microfone.CHUNK_S)):
                pass
            return gravar_frase(blocos, parametros)

    falador.falar("Pronto.")
    print("Pronto. Diga 'Ei Léo' (Ctrl+C para sair).")
    try:
        rodar_com_ativacao(
            aguardar,
            ouvir,
            lambda pcm: transcritor.transcrever(pcm, DICA_PADRAO),
            lambda texto: despacho.processar(texto, por_voz=True),
            falador.falar,
        )
    except KeyboardInterrupt:
        print("\nEncerrado.")


if __name__ == "__main__":
    main()
