"""Teste manual: calibra, grava uma frase e a salva em /tmp/frase.wav."""
import wave

from leonidas.voz import microfone
from leonidas.voz.calibracao import calibrar
from leonidas.voz.detector import ParametrosFala
from leonidas.voz.gravacao import gravar_frase

SAIDA = "/tmp/frase.wav"


def main() -> None:
    with microfone.capturar() as blocos:
        print("Fique em silêncio por 2,5 segundos...")
        limiar = calibrar(blocos, microfone.CHUNK_S)
        print(f"Limiar de voz: {limiar:.0f}. Fale agora.")
        pcm = gravar_frase(
            blocos, ParametrosFala(limiar=limiar, chunk_s=microfone.CHUNK_S)
        )
    if pcm is None:
        print("Nenhuma fala detectada.")
        return
    print(f"Fala gravada: {len(pcm) / 2 / microfone.TAXA_AUDIO:.1f} s")
    with wave.open(SAIDA, "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(microfone.TAXA_AUDIO)
        arquivo.writeframes(pcm)
    print(f"Salvo em {SAIDA}")


if __name__ == "__main__":
    main()
