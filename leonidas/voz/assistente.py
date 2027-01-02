"""Assistente de voz completo: espera "Ei Léo", ouve o comando e responde por voz."""
import os
import threading

from itertools import islice

from leonidas.voz.escuta import BLOCO_S, Escuta
from leonidas.voz.sessao import rodar_com_ativacao

ESTABILIZACAO_S = 3.0  # o arecord demora a assentar depois de aberto
MEDICAO_S = 1.0


def _pular(blocos, segundos: float) -> None:
    for _ in islice(blocos, round(segundos / BLOCO_S)):
        pass


def main() -> None:
    from leonidas.logs import configurar

    configurar()

    from leonidas import configuracao, despacho
    from leonidas import historico, persistencia
    from leonidas.voz import microfone
    from leonidas import despacho, frases
    from leonidas.voz import amostras
    from leonidas.voz.acordar import aguardar_ativacao, criar_predizer, esvaziar
    from leonidas.voz.calibracao import calibrar
    from leonidas.voz.detector import ParametrosFala
    from leonidas.voz.dica import dica_dos_apps
    from leonidas.voz.falar import Falador
    from leonidas.voz.fonte import aguardar_fonte
    from leonidas.voz.gravacao import gravar_frase
    from leonidas.voz.interrupcao import esperar_ouvindo
    from leonidas.voz.transcrever import Transcritor
    from leonidas.dispositivo.display import (Display, com_conversa, com_estado, falar_com_rosto,)
    from leonidas.dispositivo.repouso import Repouso, temperatura_do_clima
    from leonidas.interface.estado import DisplayComEstado, Publicador
    from leonidas.interface.servidor import Servidor
    from leonidas import perguntas
    from leonidas.integracoes.spotify.ouvindo import controle as spotify_ouvindo


    persistencia.ativar()
    conversas = historico.instalado()
    publicador = Publicador(guardar=conversas.guardar_conversa,
                            anteriores=conversas.ultimas_conversas())
    interface = Servidor(publicador)
    interface.iniciar()  # se falhar, só avisa: a voz não depende dela
    display = DisplayComEstado(
        Display(porta=os.environ.get("LEONIDAS_DISPLAY_PORTA")), publicador
    )
    display.conectar()

    def avisar_que_vai_pensar():
        display.estado("falando")
        falador.falar("Um instante.")
        display.estado("pensando")

    perguntas.ao_pensar = avisar_que_vai_pensar
    interface.falar = lambda texto: falador.falar(texto)
    display.estado("pensando")  # enquanto carrega voz, Whisper e wake word
    repouso = Repouso(display, temperatura_do_clima)
    repouso.iniciar()
    dica = dica_dos_apps()
    
    falador = Falador()
    transcritor = Transcritor()
    print("Carregando voz, Whisper e wake word...")
    fonte = aguardar_fonte()
    if fonte: print(f"Microfone: {fonte}.")
    falador.falar("Iniciando.")
    transcritor.transcrever(bytes(2 * microfone.TAXA_AUDIO), dica)
    prever = criar_predizer()

    try:
        with Escuta() as escuta:
            print("Fique em silêncio por 4 segundos...")
            limiar = calibrar(escuta.blocos(), BLOCO_S, ESTABILIZACAO_S, MEDICAO_S)
            print(f"Limiar de voz: {limiar:.0f}.")
            parametros = ParametrosFala(limiar=limiar, chunk_s=BLOCO_S)

            chamado_de_novo = threading.Event()

            def esperar(trabalho):
                # Só o fio da voz lê o microfone; a interface consulta direto.
                if threading.current_thread() is not threading.main_thread():
                    return trabalho()
                esvaziar(prever)
                escuta.descartar()  # joga fora o "Um instante" do próprio Leo
                try:
                    return esperar_ouvindo(trabalho, escuta.blocos(), prever)
                except perguntas.Interrompido:
                    chamado_de_novo.set()
                    raise

            perguntas.esperar = esperar
            despacho.variar = frases.Variador().variar

            def aguardar():
                if chamado_de_novo.is_set():  # já chamaram: não espere outro "Ei Léo"
                    chamado_de_novo.clear()
                    return
                spotify_ouvindo.ao_voltar()  # devolve o play, se foi o Leo que pausou
                esvaziar(prever)
                escuta.descartar()
                nota = aguardar_ativacao(escuta.blocos(), prever)
                print(f"Ativado (nota {nota:.2f}).")
                spotify_ouvindo.ao_ativar()  # pausa a música para ouvir você

            def ouvir():
                escuta.descartar()
                blocos = escuta.blocos()
                _pular(blocos, configuracao.atual().valor("voz.guarda_s"))
                return gravar_frase(blocos, parametros)

            def transcrever(pcm):
                texto = transcritor.transcrever(pcm, dica)
                amostras.guardar(pcm, texto)
                return texto

            falador.falar("Pronto.")
            print("Pronto. Diga 'Ei Léo' (Ctrl+C para sair).")
            rodar_com_ativacao(
                com_estado(display, "neutro", aguardar),
                com_estado(display, "ouvindo", ouvir),
                com_estado(display, "pensando", transcrever),
                publicador.conversa(com_conversa(
                    display,
                    lambda texto: despacho.processar(texto, por_voz=True),
                )),
                falar_com_rosto(display, falador.falar, despacho.retirar_reacao),
                aguardando=despacho.aguardando_resposta,
            )
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        spotify_ouvindo.ao_voltar()
        repouso.parar()
        display.estado("neutro")
        display.fechar()
        interface.parar()


if __name__ == "__main__":
    main()
