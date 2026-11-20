"""Consulta e ajuste de configurações por voz: só as marcadas como mudáveis por voz."""
import json
import logging
import os
import re
import tomllib
from pathlib import Path

from leonidas.configuracao.leitor import _pasta_ajustes, carregar, recarregar
from leonidas.configuracao.opcao import Opcao
from leonidas.configuracao.registro import obter

log = logging.getLogger(__name__)

_CHAVE_SIMPLES = re.compile(r"[A-Za-z0-9_-]+")


def _opcao_por_voz(chave: str) -> Opcao:
    opcao = obter(chave)
    if not opcao.por_voz:
        raise ValueError(f"{chave} não pode ser configurada por voz")
    return opcao


def _falar_numero(valor) -> str:
    return str(round(valor, 4)).replace(".", ",")


def _proximo(opcao: Opcao, atual, sentido: int):
    novo = atual + sentido * opcao.passo
    novo = round(min(opcao.maximo, max(opcao.minimo, novo)), 6)
    return int(novo) if isinstance(opcao.padrao, int) else float(novo)


def _valor_toml(valor) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, str):
        return json.dumps(valor, ensure_ascii=False)
    raise TypeError(f"valor não suportado no arquivo de ajustes: {valor!r}")


def _chave_toml(nome: str) -> str:
    return nome if _CHAVE_SIMPLES.fullmatch(nome) else json.dumps(nome, ensure_ascii=False)


def _serializar(dados: dict) -> str:
    blocos = []
    for tabela, itens in dados.items():
        if not isinstance(itens, dict):
            raise TypeError(f"estrutura não suportada no arquivo de ajustes: {tabela!r}")
        linhas = [f"[{_chave_toml(tabela)}]"]
        linhas += [f"{_chave_toml(k)} = {_valor_toml(v)}" for k, v in itens.items()]
        blocos.append("\n".join(linhas))
    return "\n\n".join(blocos) + "\n"


def _gravar(pasta: Path, grupo: str, nome: str, valor) -> None:
    """Grava um valor em <pasta>/<grupo>.toml, mantendo o resto. Não sobrescreve arquivo quebrado."""
    caminho = pasta / f"{grupo}.toml"
    dados = {}
    if caminho.exists():
        with caminho.open("rb") as arquivo:
            dados = tomllib.load(arquivo)
    if not isinstance(dados.get(grupo), dict):
        dados[grupo] = {}
    dados[grupo][nome] = valor
    texto = _serializar(dados)  # antes de tocar no disco: se falhar, nada muda
    pasta.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".toml.tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)


def consultar(chave: str, *, pasta_ajustes: Path | None = None, ambiente=None) -> str:
    opcao = _opcao_por_voz(chave)
    valor = carregar(pasta_ajustes=pasta_ajustes, ambiente=ambiente).valor(chave)
    return f"{opcao.nome_falado.capitalize()} em {_falar_numero(valor)}."


def _aplicar(opcao: Opcao, novo, atual, abertura: str, pasta_ajustes, ambiente) -> str:
    """Grava `novo` nos ajustes e devolve a frase para o Leo falar."""
    nome = opcao.nome_falado.capitalize()
    pasta = _pasta_ajustes() if pasta_ajustes is None else pasta_ajustes
    try:
        _gravar(pasta, opcao.grupo, opcao.chave.partition(".")[2], novo)
    except (OSError, tomllib.TOMLDecodeError, TypeError, ValueError):
        log.exception("config: não consegui gravar o ajuste de %s", opcao.chave)
        return "Não consegui gravar o ajuste."
    depois = carregar(pasta_ajustes=pasta_ajustes, ambiente=ambiente)
    if pasta_ajustes is None:
        recarregar()  # a próxima fala já usa o valor novo
    if depois.valor(opcao.chave) != novo:
        return (f"Gravei o ajuste, mas uma variável de ambiente está mandando. "
                f"{nome} continua em {_falar_numero(depois.valor(opcao.chave))}.")
    return f"{abertura} {nome} de {_falar_numero(atual)} para {_falar_numero(novo)}."


def ajustar(chave: str, sentido: int, *, pasta_ajustes: Path | None = None, ambiente=None) -> str:
    """sentido +1 aumenta o número e -1 diminui. Devolve a frase para o Leo falar."""
    opcao = _opcao_por_voz(chave)
    nome = opcao.nome_falado.capitalize()
    rotulo = opcao.rotulos_voz[1 if sentido > 0 else 0]
    atual = carregar(pasta_ajustes=pasta_ajustes, ambiente=ambiente).valor(chave)
    novo = _proximo(opcao, atual, sentido)
    if novo == atual:
        return f"{nome} já está no limite, {_falar_numero(atual)}. Não dá para ir {rotulo}."
    return _aplicar(opcao, novo, atual, f"Ok, {rotulo}.", pasta_ajustes, ambiente)


def definir(chave: str, valor: float, *, pasta_ajustes: Path | None = None, ambiente=None) -> str:
    """Define um valor exato, dentro dos limites da configuração."""
    opcao = _opcao_por_voz(chave)
    nome = opcao.nome_falado.capitalize()
    valor = round(float(valor), 4)
    if isinstance(opcao.padrao, int):
        if valor != int(valor):
            return f"Não dá. {nome} precisa ser um número inteiro."
        valor = int(valor)
    if not opcao.minimo <= valor <= opcao.maximo:
        return (f"Não dá. {nome} vai de {_falar_numero(opcao.minimo)} "
                f"a {_falar_numero(opcao.maximo)}.")
    atual = carregar(pasta_ajustes=pasta_ajustes, ambiente=ambiente).valor(chave)
    if valor == atual:
        return f"{nome} já está em {_falar_numero(atual)}."
    return _aplicar(opcao, valor, atual, "Ok.", pasta_ajustes, ambiente)


def _remover(pasta: Path, grupo: str, nome: str) -> bool:
    """Tira a chave do arquivo de ajustes (e o arquivo, se sobrar vazio). False se não estava lá."""
    caminho = pasta / f"{grupo}.toml"
    if not caminho.exists():
        return False
    with caminho.open("rb") as arquivo:
        dados = tomllib.load(arquivo)
    tabela = dados.get(grupo)
    if not isinstance(tabela, dict) or nome not in tabela:
        return False
    del tabela[nome]
    if not tabela:
        del dados[grupo]
    if dados:
        texto = _serializar(dados)
        temporario = caminho.with_suffix(".toml.tmp")
        temporario.write_text(texto, encoding="utf-8")
        os.replace(temporario, caminho)
    else:
        caminho.unlink()
    return True


def restaurar(chave: str, *, pasta_ajustes: Path | None = None, ambiente=None) -> str:
    """Volta ao padrão: tira o ajuste do arquivo, e o valor passa a ser o dos config/*.toml."""
    opcao = _opcao_por_voz(chave)
    nome = opcao.nome_falado.capitalize()
    pasta = _pasta_ajustes() if pasta_ajustes is None else pasta_ajustes
    try:
        tirou = _remover(pasta, opcao.grupo, chave.partition(".")[2])
    except (OSError, tomllib.TOMLDecodeError, TypeError, ValueError):
        log.exception("config: não consegui restaurar %s", chave)
        return "Não consegui gravar o ajuste."
    if pasta_ajustes is None:
        recarregar()
    if not tirou:
        return f"{nome} já está no padrão, {_falar_numero(opcao.padrao)}."
    atual = carregar(pasta_ajustes=pasta_ajustes, ambiente=ambiente).valor(chave)
    if atual != opcao.padrao:
        return (f"Tirei o ajuste, mas uma variável de ambiente está mandando. "
                f"{nome} continua em {_falar_numero(atual)}.")
    return f"Ok. {nome} voltou ao padrão, {_falar_numero(opcao.padrao)}."