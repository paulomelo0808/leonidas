"""Skills da pasta atual da navegação: esquecer, abrir um programa nela e copiar o caminho."""

from pathlib import Path

from leonidas.apps.indice import App
from leonidas.apps.lancador import lancar_terminal
from leonidas.apps.leitura import ler_entrada
from leonidas.arquivos import area
from leonidas.arquivos.acoes import ErroAcao
from leonidas.registry import skill
from leonidas.skills import apps as programas
from leonidas.skills import arquivos as base
from leonidas.skills import arquivos_abrir_com as com_programa


def _dados(app: App) -> dict[str, str]:
    try:
        return ler_entrada(app.caminho)
    except OSError:
        return {}


def _abrir_terminal(app: App, pasta: Path) -> str:
    if "gnome-terminal" not in _dados(app).get("Exec", ""):
        return f"Só sei abrir o terminal do GNOME dentro de uma pasta; {app.nome} não."
    if not lancar_terminal(pasta):
        return f"Não consegui abrir {app.nome} em {pasta.name}."
    return f"Abrindo {app.nome} em {pasta.name}."


def _copiar(caminho: Path) -> str:
    try:
        area.copiar_texto(str(caminho))
    except ErroAcao as erro:
        return str(erro)
    return f"Copiei o caminho de {caminho.name}."


@skill(
    "esquecer_pasta",
    descricao="Esquece a pasta atual e o histórico da navegação por voz.",
    exemplo="esqueça a pasta atual",
)
def esquecer_pasta() -> str:
    if base._navegacao.atual() is None:
        return "Não estou em nenhuma pasta."
    base._navegacao.esquecer()
    return "Pronto, esqueci a pasta atual."


@skill(
    "abrir_aqui",
    parametros=("app",),
    descricao="Abre um programa na pasta atual da navegação; o terminal abre dentro dela.",
    exemplo="abra o Zed aqui",
)
def abrir_aqui(app: str) -> str:
    pasta = base._navegacao.atual()
    if pasta is None:
        return "Abra uma pasta primeiro."
    achado = programas._encontrar(app)
    if achado is None:
        return f"Não encontrei um programa chamado {app}."
    if "TerminalEmulator" in _dados(achado).get("Categories", ""):
        return _abrir_terminal(achado, pasta)
    return com_programa._lancar(achado, pasta)


@skill(
    "copiar_caminho_atual",
    descricao="Copia para a área de transferência o caminho da pasta atual.",
    exemplo="copie o caminho da pasta atual",
)
def copiar_caminho_atual() -> str:
    pasta = base._navegacao.atual()
    if pasta is None:
        return "Abra uma pasta primeiro."
    return _copiar(pasta)


@skill(
    "copiar_caminho",
    parametros=("tipo", "nome"),
    descricao="Copia para a área de transferência o caminho de um arquivo ou pasta.",
    exemplo="copie o caminho do arquivo relatório",
)
def copiar_caminho(tipo: str, nome: str) -> str:
    item = base._um(tipo, nome, desempatar=True, navegando=True)
    if isinstance(item, str):
        return item
    return _copiar(item)
