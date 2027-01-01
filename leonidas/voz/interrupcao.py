"""Espera um trabalho demorado sem deixar de ouvir o "Ei Léo"."""
import threading

from leonidas.perguntas import Interrompido
from leonidas.voz.acordar import aguardar_ativacao


def esperar_ouvindo(trabalho, blocos, prever, limiar=None):
    """Devolve o resultado do trabalho, ou levanta Interrompido se chamarem o Leo.

    A consulta abandonada termina sozinha em segundo plano e é descartada.
    """
    pronto = threading.Event()
    saida = {}

    def rodar():
        try:
            saida["valor"] = trabalho()
        except Exception as erro:  # noqa: BLE001 - repassado a quem espera
            saida["erro"] = erro
        finally:
            pronto.set()

    def ate_terminar():
        for bloco in blocos:
            if pronto.is_set():
                return
            yield bloco

    threading.Thread(target=rodar, daemon=True).start()
    if aguardar_ativacao(ate_terminar(), prever, limiar) is not None:
        raise Interrompido
    pronto.wait()
    if "erro" in saida:
        raise saida["erro"]
    return saida["valor"]
