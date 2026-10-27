"""Sessão de voz com wake word: ativa por "Ei Léo" e conversa até o silêncio."""
from leonidas.encerrar import Encerrar
from leonidas.voz.laco import limpar_para_fala
from leonidas.voz.limpeza import limpar_transcricao

SAUDACAO = "Sim?"
SILENCIO = "silencio"
CONTINUA = "continua"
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


def executar_sessao(ouvir, transcrever, processar, falar) -> bool:
    """Conversa sem wake word até o silêncio. False se o assistente deve desligar."""
    while True:
        resultado = executar_turno(ouvir, transcrever, processar, falar)
        if resultado == ENCERRAR:
            return False
        if resultado == SILENCIO:
            return True


def rodar_com_ativacao(aguardar, ouvir, transcrever, processar, falar) -> None:
    """Espera a wake word, diz "Sim?" e conversa; repete até o comando de desligar."""
    while True:
        aguardar()
        falar(SAUDACAO)
        if not executar_sessao(ouvir, transcrever, processar, falar):
            return
