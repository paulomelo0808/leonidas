"""Registro central das configurações, no mesmo espírito do registry das skills."""
from leonidas.configuracao.opcao import Opcao

_OPCOES: dict[str, Opcao] = {}


def registrar(opcao: Opcao) -> Opcao:
    if opcao.chave in _OPCOES:
        raise ValueError(f"configuração repetida: {opcao.chave}")
    _OPCOES[opcao.chave] = opcao
    return opcao


def obter(chave: str) -> Opcao:
    if chave not in _OPCOES:
        raise KeyError(f"configuração desconhecida: {chave}")
    return _OPCOES[chave]


def todas() -> list[Opcao]:
    return sorted(_OPCOES.values(), key=lambda o: o.chave)


def por_voz() -> list[Opcao]:
    return [o for o in todas() if o.por_voz]