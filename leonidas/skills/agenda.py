from leonidas.integracoes.google import agenda
from leonidas.registry import skill


@skill(
    "agenda",
    parametros=("quando",),
    descricao="Diz os compromissos de hoje ou de amanhã no Google Calendar.",
    exemplo="o que tenho hoje",
)
def compromissos(quando: str | None) -> str:
    dia, rotulo = (1, "amanhã") if quando == "amanha" else (0, "hoje")
    try:
        return agenda.falar(agenda.eventos(dia), rotulo)
    except agenda.ErroAgenda as erro:
        return str(erro)
