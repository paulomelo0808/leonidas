"""Sessão de voz com wake word: "Ei Léo" abre uma sessão de uma única pergunta."""
from leonidas.encerrar import Encerrar
from leonidas.voz.laco import limpar_para_fala
from leonidas.voz.limpeza import limpar_transcricao

SAUDACAO = "Sim?"
SILENCIO = "silencio"
CONTINUA = "continua"  # o Leo respondeu; a sessão só segue se ele esperar uma resposta
ENCERRAR = "encerrar"


def executar_turno(ouvir, transcrever, processar, falar) -> str:
    """Um turno de conversa. Devolve SILENCIO, CONTINUA ou ENCERRAR."""
    pcm = ouvir()
    if pcm is None:
        return SILENCIO
    texto = limpar_transcricao(transcrever(pcm))
    if not texto:
        return SILENCIO
    print(f"Ouvi: {texto}")
    try:
        resposta = processar(texto)
    except Encerrar as despedida:
        falar(limpar_para_fala(str(despedida)))
        return ENCERRAR
    print(f"Respondi: {resposta}")
    falar(limpar_para_fala(resposta))
    return CONTINUA


def executar_sessao(
    ouvir, transcrever, processar, falar, aguardando=lambda: False
) -> bool:
    """Uma pergunta, uma resposta, fim. False se o assistente deve desligar.

    Exceção: se o Leo acabou de fazer uma pergunta (confirmação de sim/não ou
    pergunta aberta), a sessão continua para receber a resposta. `aguardando`
    diz se há uma pergunta pendente.
    """
    while True:
        resultado = executar_turno(ouvir, transcrever, processar, falar)
        if resultado == ENCERRAR:
            return False
        if resultado == SILENCIO or not aguardando():
            return True


def rodar_com_ativacao(
    aguardar, ouvir, transcrever, processar, falar, aguardando=lambda: False
) -> None:
    """Espera a wake word, diz "Sim?", atende uma pergunta; repete até desligar."""
    while True:
        aguardar()
        falar(SAUDACAO)
        if not executar_sessao(ouvir, transcrever, processar, falar, aguardando):
            return