from leonidas.configuracao import leitor
from leonidas.integracoes import clima
from leonidas.registry import skill

_SEM_REDE = "Não consegui consultar o tempo agora."
_DIAS = {"hoje": ("Hoje", 0), "amanha": ("Amanhã", 1)}


def _rotulo(quando: str | None) -> tuple[str, int]:
    return _DIAS.get(quando or "hoje", _DIAS["hoje"])


def _consultar() -> clima.Tempo | None:
    config = leitor.atual()
    try:
        return clima.buscar(
            config.valor("clima.latitude"),
            config.valor("clima.longitude"),
            timeout=config.valor("clima.timeout_s"),
        )
    except clima.ErroClima:
        return None


@skill(
    "clima_agora",
    descricao="Diz a temperatura e o tempo de agora em Montes Claros.",
    exemplo="como está o tempo",
)
def clima_agora() -> str:
    tempo = _consultar()
    return _SEM_REDE if tempo is None else clima.falar_agora(tempo)


@skill(
    "clima_previsao",
    parametros=("quando",),
    descricao="Diz a previsão do tempo de hoje ou de amanhã.",
    exemplo="qual a previsão para amanhã",
)
def clima_previsao(quando: str | None) -> str:
    rotulo, indice = _rotulo(quando)
    tempo = _consultar()
    if tempo is None:
        return _SEM_REDE
    return clima.falar_dia(tempo.dias[indice], rotulo)


@skill(
    "clima_chuva",
    parametros=("quando",),
    descricao="Diz se vai chover hoje ou amanhã.",
    exemplo="vai chover amanhã",
)
def clima_chuva(quando: str | None) -> str:
    rotulo, indice = _rotulo(quando)
    tempo = _consultar()
    if tempo is None:
        return _SEM_REDE
    return clima.falar_chuva(tempo.dias[indice], rotulo)