"""Skills de copiar ou mover vários arquivos de uma vez ("mova todos os PDFs...")."""

from pathlib import Path

from leonidas.arquivos import acoes, historico, lote
from leonidas.arquivos.raizes import dentro_da_home
from leonidas.confirmacao import Confirmacao
from leonidas.registry import skill
from leonidas.skills import arquivos as base

_PREPOSICOES = {"de", "da", "do", "dos", "das", "em", "na", "no"}
_ORIGEM_AQUI = base._AQUI | {"daqui", "desta pasta", "dessa pasta", "nesta pasta", "nessa pasta"}


def _origem(texto: str) -> Path | str:
    """A pasta de onde sair: "de downloads", "da pasta atual", "daqui"."""
    palavras = texto.split()
    while palavras and palavras[0] in _PREPOSICOES:
        palavras = palavras[1:]
    nome = " ".join(palavras)
    if nome in _ORIGEM_AQUI:
        return base._navegacao.atual() or "Abra uma pasta primeiro."
    return base._um("pasta", nome, desempatar=True, navegando=True)


def _destino(destino: str, pasta: Path) -> Path | str:
    """A pasta de chegada; "pasta acima" é a de cima da pasta de origem do lote."""
    if destino in base._ACIMA:
        pai = pasta.parent
        if not dentro_da_home(pai, base._home()):
            return "Não há pasta acima; já estou na pasta pessoal."
        return pai
    return base._pasta_destino(destino, pasta)


def _quantos(tipo: lote.Categoria, total: int) -> str:
    return f"{total} {tipo.singular if total == 1 else tipo.plural}"


def _relatar(passado: str, tipo: lote.Categoria, total: int, resultado, alvo: Path) -> str:
    if resultado.feitos == total:
        return f"{passado} {_quantos(tipo, total)} para {alvo.name}."
    substantivo = tipo.singular if total == 1 else tipo.plural
    texto = f"{passado} {resultado.feitos} de {total} {substantivo} para {alvo.name}."
    if resultado.ja_existiam:
        verbo = "já existia" if resultado.ja_existiam == 1 else "já existiam"
        texto += f" {resultado.ja_existiam} {verbo} lá."
    if resultado.falhas:
        verbo = "deu" if resultado.falhas == 1 else "deram"
        texto += f" {resultado.falhas} {verbo} erro."
    return texto


def _executar_lote(verbo, passado, operacao, tipo, itens, pasta, alvo, home) -> str:
    with historico.HISTORICO.agrupar() as grupo:
        resultado = lote.executar(operacao, itens, alvo, home)
        feitos = resultado.feitos
        if feitos and verbo == "Mover":
            grupo.descrever(
                f"Desfazer: mover de volta {_quantos(tipo, feitos)} para {pasta.name}?",
                f"Voltei {_quantos(tipo, feitos)} para {pasta.name}.",
            )
        elif feitos:
            copias = "1 cópia feita" if feitos == 1 else f"{feitos} cópias feitas"
            grupo.descrever(
                f"Desfazer: mandar para a lixeira {copias} em {alvo.name}?",
                "Mandei as cópias para a lixeira.",
            )
    return _relatar(passado, tipo, len(itens), resultado, alvo)


def _montar(verbo, passado, operacao, categoria, origem, destino) -> str | Confirmacao:
    tipo = lote.categoria(categoria)
    if tipo is None:
        return f"Não sei o que são {categoria}. Sei: {lote.nomes_falados()}."
    pasta = _origem(origem)
    if isinstance(pasta, str):
        return pasta
    alvo = _destino(destino, pasta)
    if isinstance(alvo, str):
        return alvo
    if alvo.resolve() == pasta.resolve():
        return "A origem e o destino são a mesma pasta."
    itens = lote.encontrar(pasta, tipo)
    if not itens:
        return f"Não achei {tipo.plural} em {pasta.name}."
    if len(itens) > lote.MAXIMO:
        return f"São {len(itens)} {tipo.plural} em {pasta.name}; é coisa demais para fazer por voz."
    home = base._home()
    return Confirmacao(
        f"{verbo} {_quantos(tipo, len(itens))} de {pasta.name} para {alvo.name}? Diga sim ou não.",
        lambda: _executar_lote(verbo, passado, operacao, tipo, itens, pasta, alvo, home),
    )


def mover_lote(categoria: str, origem: str, destino: str) -> str | Confirmacao:
    return _montar("Mover", "Movi", acoes.mover, categoria, origem, destino)


def copiar_lote(categoria: str, origem: str, destino: str) -> str | Confirmacao:
    return _montar("Copiar", "Copiei", acoes.copiar, categoria, origem, destino)


# Como em copiar/mover: a própria skill monta a pergunta de confirmação.
skill(
    "mover_lote",
    ("categoria", "origem", "destino"),
    True,
    mover_lote,
    descricao="Move para outra pasta todos os arquivos de uma categoria (PDFs, imagens...) do primeiro nível de uma pasta.",
    exemplo="mova todos os PDFs de Downloads para Documentos",
)(mover_lote)
skill(
    "copiar_lote",
    ("categoria", "origem", "destino"),
    True,
    copiar_lote,
    descricao="Copia para outra pasta todos os arquivos de uma categoria (PDFs, imagens...) do primeiro nível de uma pasta.",
    exemplo="copie todas as imagens da pasta atual para Fotos",
)(copiar_lote)
