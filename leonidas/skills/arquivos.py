"""Skills de arquivos e pastas: abrir, copiar, mover e excluir (com confirmação)."""

from pathlib import Path

from leonidas.arquivos import acoes, alvo, navegacao
from leonidas.arquivos.abrir import abrir as abrir_caminho
from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.janela_arquivos import JanelaArquivos
from leonidas.arquivos.raizes import dentro_da_home
from leonidas.confirmacao import Confirmacao
from leonidas.registry import skill

# A pasta em que o usuário está navegando; vale para abrir pasta e arquivo.
_navegacao = navegacao.Navegacao()

# A janela do Arquivos que é reaproveitada: só a primeira pasta abre janela nova.
_janela = JanelaArquivos(abrir_nova=lambda pasta: abrir_caminho(pasta, _home()))

# Palavras que a fala coloca antes do nome ("a pasta de downloads").
_LIGACAO = {"a", "o", "as", "os", "de", "do", "da", "pasta"}


def _home() -> Path:
    return Path.home()


def _variantes(falado: str):
    """O nome como falado e, depois, sem as palavras de ligação do começo."""
    palavras = falado.split()
    while palavras:
        yield " ".join(palavras)
        if palavras[0] not in _LIGACAO:
            return
        palavras = palavras[1:]


def _resolver(tipo: str, falado: str) -> tuple[Path, ...]:
    achar = alvo.resolver_pasta if tipo == "pasta" else alvo.resolver_arquivo
    for variante in _variantes(falado):
        achados = achar(variante, _home())
        if achados:
            return achados
    return ()


def _mais_raso(achados: tuple[Path, ...]) -> Path | None:
    """O caminho mais perto da home, se ele for o único nesse nível."""
    menor = min(len(c.parts) for c in achados)
    rasos = [c for c in achados if len(c.parts) == menor]
    return rasos[0] if len(rasos) == 1 else None


def _resolver_navegando(tipo: str, falado: str) -> tuple[Path, ...]:
    """Como _resolver, mas começando pela pasta atual e aceitando "pasta barra pasta"."""
    achar = (
        navegacao.resolver_pasta_falada
        if tipo == "pasta"
        else navegacao.resolver_arquivo_falado
    )
    atual = _navegacao.atual()
    for variante in _variantes(falado):
        achados = achar(variante, _home(), atual)
        if achados:
            return achados
    return ()


def _um(
    tipo: str, falado: str, desempatar: bool = False, navegando: bool = False
) -> Path | str:
    """O caminho encontrado ou a resposta (nada achado, ou mais de um).

    Com desempatar, o item mais perto da home vence (só para ações sem risco,
    como abrir: "a pasta leonidas" dentro de "leonidas").
    """
    achados = (
        _resolver_navegando(tipo, falado) if navegando else _resolver(tipo, falado)
    )
    if len(achados) > 1 and desempatar:
        raso = _mais_raso(achados)
        if raso is not None:
            return raso
    if not achados:
        artigo = "a pasta" if tipo == "pasta" else "o arquivo"
        return f"Não encontrei {artigo} {falado}."
    if len(achados) > 1:
        onde = ", ".join(sorted({c.parent.name for c in achados})[:3])
        return (
            f"Achei {len(achados)} {tipo}s chamados {falado}, em {onde}. "
            "Não sei qual escolher."
        )
    return achados[0]


def _executar(acao, sucesso: str) -> str:
    try:
        acao()
    except ErroAcao as erro:
        return str(erro)
    return sucesso


def _abrir(tipo: str, nome: str) -> str:
    caminho = _um(tipo, nome, desempatar=True, navegando=True)
    if isinstance(caminho, str):
        return caminho
    try:
        if tipo == "pasta":
            if not (caminho.is_dir() and dentro_da_home(caminho, _home())):
                return f"Não encontrei a pasta {nome}."
            _janela.ir_para(caminho)
        else:
            abrir_caminho(caminho, _home())
    except ErroAcao as erro:
        return str(erro)
    if tipo == "pasta":
        _navegacao.lembrar(caminho)  # a próxima pasta é procurada a partir daqui
    return f"Abrindo {caminho.name}."


@skill(
    "abrir_pasta",
    parametros=("nome",),
    descricao="Abre uma pasta no gerenciador de arquivos, sempre na mesma janela, lembrando em qual pasta está.",
    exemplo="abra a pasta Downloads",
)
def abrir_pasta(nome: str) -> str:
    return _abrir("pasta", nome)


@skill(
    "abrir_arquivo",
    parametros=("nome",),
    descricao="Abre um arquivo com o programa padrão.",
    exemplo="abra o arquivo relatório",
)
def abrir_arquivo(nome: str) -> str:
    return _abrir("arquivo", nome)


@skill(
    "voltar",
    descricao="Volta para a pasta aberta antes, na navegação de pastas.",
    exemplo="voltar",
)
def voltar() -> str:
    try:
        destino = _navegacao.voltar(_janela.ir_para)
    except ErroAcao as erro:
        return str(erro)
    if destino is None:
        return "Não tenho uma pasta anterior."
    return f"Voltando para {destino.name}."


@skill(
    "avancar",
    descricao="Avança para a pasta seguinte, depois de ter voltado.",
    exemplo="avançar",
)
def avancar() -> str:
    try:
        destino = _navegacao.avancar(_janela.ir_para)
    except ErroAcao as erro:
        return str(erro)
    if destino is None:
        return "Não tenho uma pasta seguinte."
    return f"Avançando para {destino.name}."


@skill(
    "pasta_acima",
    descricao="Sobe para a pasta que contém a pasta atual.",
    exemplo="pasta acima",
)
def pasta_acima() -> str:
    atual = _navegacao.atual()
    if atual is None:
        return "Abra uma pasta primeiro."
    pai = atual.parent
    if not dentro_da_home(pai, _home()):
        return "Já estou na pasta pessoal."
    try:
        _janela.ir_para(pai)
    except ErroAcao as erro:
        return str(erro)
    _navegacao.lembrar(pai)
    return f"Subindo para {pai.name}."
    

def copiar_item(tipo: str, nome: str, destino: str) -> str | Confirmacao:
    origem = _um(tipo, nome)
    if isinstance(origem, str):
        return origem
    pasta = _um("pasta", destino)
    if isinstance(pasta, str):
        return pasta
    home = _home()
    return Confirmacao(
        f"Copiar {origem.name} para {pasta.name}? Diga sim ou não.",
        lambda: _executar(
            lambda: acoes.copiar(origem, pasta, home),
            f"Copiei {origem.name} para {pasta.name}.",
        ),
    )


def mover_item(tipo: str, nome: str, destino: str) -> str | Confirmacao:
    origem = _um(tipo, nome)
    if isinstance(origem, str):
        return origem
    pasta = _um("pasta", destino)
    if isinstance(pasta, str):
        return pasta
    home = _home()
    return Confirmacao(
        f"Mover {origem.name} para {pasta.name}? Diga sim ou não.",
        lambda: _executar(
            lambda: acoes.mover(origem, pasta, home),
            f"Movi {origem.name} para {pasta.name}.",
        ),
    )


def excluir_item(tipo: str, nome: str) -> str | Confirmacao:
    origem = _um(tipo, nome)
    if isinstance(origem, str):
        return origem
    home = _home()
    return Confirmacao(
        f"Mandar {origem.name} para a lixeira? Diga sim ou não.",
        lambda: _executar(
            lambda: acoes.lixeira(origem, home),
            f"Mandei {origem.name} para a lixeira.",
        ),
    )


# A própria skill monta a pergunta: por voz o despacho usa a prévia no lugar
# da confirmação genérica, e por texto a skill devolve a mesma Confirmacao.
skill(
    "copiar",
    ("tipo", "nome", "destino"),
    True,
    copiar_item,
    descricao="Copia um arquivo ou pasta para outra pasta, pedindo confirmação.",
    exemplo="copie o arquivo relatório para Documentos",
)(copiar_item)
skill(
    "mover",
    ("tipo", "nome", "destino"),
    True,
    mover_item,
    descricao="Move um arquivo ou pasta para outra pasta, pedindo confirmação.",
    exemplo="mova o arquivo relatório para Documentos",
)(mover_item)
skill(
    "excluir",
    ("tipo", "nome"),
    True,
    excluir_item,
    descricao="Manda um arquivo ou pasta para a lixeira, pedindo confirmação.",
    exemplo="exclua o arquivo relatório",
)(excluir_item)