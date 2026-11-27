from leonidas.configuracao import segredos
from leonidas.integracoes import ntfy
from leonidas.registry import skill


@skill(
    "aviso_teste",
    descricao="Manda um aviso de teste para o celular, pelo ntfy.",
    exemplo="mande um aviso de teste para o celular",
)
def aviso_teste() -> str:
    topico = segredos.obter("ntfy_topico")
    if topico is None:
        return "Falta configurar o tópico do ntfy."
    servidor = segredos.obter("ntfy_servidor") or ntfy.SERVIDOR_PADRAO
    try:
        ntfy.enviar("Teste do Leonidas: o aviso chegou.", topico, titulo="Leonidas", servidor=servidor)
    except ntfy.ErroNtfy:
        return "Não consegui enviar o aviso."
    return "Aviso enviado para o celular."