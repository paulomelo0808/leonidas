"""Leitor de configuração.

Camadas, da mais fraca para a mais forte: registro no código, config/<grupo>.toml,
~/.config/leonidas/<grupo>.toml e variáveis de ambiente LEONIDAS_<GRUPO>_<NOME>.
Arquivo faltando ou quebrado nunca derruba o Leo: ele sobe com o que tiver e avisa no log.
"""
import functools
import logging
import math
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from leonidas.configuracao.opcao import Opcao
from leonidas.configuracao.registro import obter, todas

log = logging.getLogger(__name__)

PASTA_PADROES = Path(__file__).resolve().parents[2] / "config"
PREFIXO_AMBIENTE = "LEONIDAS_"


@dataclass(frozen=True)
class Configuracao:
    valores: dict[str, tuple[int | float, str]]  # chave -> (valor, de onde veio)

    def valor(self, chave: str) -> int | float:
        obter(chave)  # falha com KeyError claro se a chave não existe
        return self.valores[chave][0]

    def origem(self, chave: str) -> str:
        obter(chave)
        return self.valores[chave][1]


def _pasta_ajustes() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "leonidas"


def _validar(opcao: Opcao, bruto) -> int | float:
    """Devolve o valor aceito ou levanta ValueError explicando o motivo."""
    if isinstance(bruto, bool) or not isinstance(bruto, (int, float)):
        raise ValueError(f"esperava um número, veio {bruto!r}")
    if not math.isfinite(bruto):
        raise ValueError(f"valor inválido: {bruto!r}")
    if isinstance(opcao.padrao, int):
        if bruto != int(bruto):
            raise ValueError(f"esperava um inteiro, veio {bruto!r}")
        valor = int(bruto)
    else:
        valor = float(bruto)
    if not opcao.minimo <= valor <= opcao.maximo:
        raise ValueError(f"{valor} fora do intervalo {opcao.minimo} a {opcao.maximo}")
    return valor


def _aceitar(valores: dict, chave: str, bruto, origem: str) -> None:
    try:
        opcao = obter(chave)
    except KeyError:
        log.warning("config: %s em %s não existe; ignorada", chave, origem)
        return
    try:
        valores[chave] = (_validar(opcao, bruto), origem)
    except ValueError as erro:
        log.warning("config: %s em %s ignorada (%s)", chave, origem, erro)


def _ler_toml(caminho: Path, obrigatorio: bool) -> dict:
    try:
        with caminho.open("rb") as arquivo:
            return tomllib.load(arquivo)
    except FileNotFoundError:
        if obrigatorio:
            log.warning("config: %s não existe; usando os padrões do código", caminho)
        return {}
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as erro:
        log.warning("config: não consegui ler %s (%s); arquivo ignorado", caminho, erro)
        return {}


def _camada_arquivo(valores: dict, grupo: str, caminho: Path, obrigatorio: bool) -> None:
    tabela = _ler_toml(caminho, obrigatorio).get(grupo, {})
    if not isinstance(tabela, dict):
        log.warning("config: [%s] em %s precisa ser uma tabela; ignorada", grupo, caminho)
        return
    for nome, bruto in tabela.items():
        _aceitar(valores, f"{grupo}.{nome}", bruto, str(caminho))


def _camada_ambiente(valores: dict, ambiente) -> None:
    for opcao in todas():
        variavel = PREFIXO_AMBIENTE + opcao.chave.upper().replace(".", "_")
        texto = ambiente.get(variavel)
        if texto is None:
            continue
        try:
            bruto = float(texto)
        except ValueError:
            log.warning("config: %s=%r ignorada (esperava um número)", variavel, texto)
            continue
        _aceitar(valores, opcao.chave, bruto, f"variável {variavel}")


def carregar(pasta_padroes: Path | None = None, pasta_ajustes: Path | None = None,
             ambiente=None) -> Configuracao:
    pasta_padroes = PASTA_PADROES if pasta_padroes is None else pasta_padroes
    pasta_ajustes = _pasta_ajustes() if pasta_ajustes is None else pasta_ajustes
    ambiente = os.environ if ambiente is None else ambiente

    valores = {o.chave: (o.padrao, "registro") for o in todas()}
    for grupo in sorted({o.grupo for o in todas()}):
        _camada_arquivo(valores, grupo, pasta_padroes / f"{grupo}.toml", obrigatorio=True)
        _camada_arquivo(valores, grupo, pasta_ajustes / f"{grupo}.toml", obrigatorio=False)
    _camada_ambiente(valores, ambiente)
    return Configuracao(valores)


@functools.cache
def atual() -> Configuracao:
    return carregar()


def recarregar() -> Configuracao:
    atual.cache_clear()
    return atual()