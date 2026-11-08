"""Navegação por voz: lembra a última pasta aberta e entende caminhos com "barra"."""

import itertools
import time
from pathlib import Path

from leonidas.arquivos import alvo
from leonidas.texto import normalizar

TEMPO_MEMORIA = 600.0  # segundos até esquecer a pasta em que se está
SEPARADOR = "barra"
MAXIMO_PALAVRAS_SEM_SEPARADOR = 6  # acima disso não tenta fatiar o nome em pastas


class Navegacao:
    """A pasta em que o usuário está, até um tempo sem uso ou ela deixar de existir."""

    def __init__(self, relogio=time.monotonic, tempo: float = TEMPO_MEMORIA):
        self._relogio = relogio
        self._tempo = tempo
        self._pasta: Path | None = None
        self._desde = 0.0

    def atual(self) -> Path | None:
        if self._pasta is None:
            return None
        if self._relogio() - self._desde > self._tempo or not self._pasta.is_dir():
            self._pasta = None
            return None
        return self._pasta

    def lembrar(self, pasta: Path) -> None:
        self._pasta = Path(pasta)
        self._desde = self._relogio()

    def esquecer(self) -> None:
        self._pasta = None


def _grupos(falado: str) -> list[list[str]]:
    """As palavras do que foi falado, separadas onde houve "barra"."""
    grupos: list[list[str]] = []
    atual: list[str] = []
    for palavra in normalizar(falado).split():
        if palavra == SEPARADOR:
            if atual:
                grupos.append(atual)
                atual = []
        else:
            atual.append(palavra)
    if atual:
        grupos.append(atual)
    return grupos


def _segmentacoes(grupos: list[list[str]]):
    """Jeitos de ler o falado como caminho, do mais simples ao mais fatiado."""
    if len(grupos) != 1:
        yield [" ".join(g) for g in grupos]
        return
    palavras = grupos[0]
    yield [" ".join(palavras)]  # tudo é o nome de uma pasta só
    if len(palavras) > MAXIMO_PALAVRAS_SEM_SEPARADOR:
        return
    for cortes in range(1, len(palavras)):
        for posicoes in itertools.combinations(range(1, len(palavras)), cortes):
            limites = (0, *posicoes, len(palavras))
            yield [" ".join(palavras[a:b]) for a, b in zip(limites, limites[1:])]


def _comecar(segmento: str, home: Path, atual: Path | None) -> tuple[Path, ...]:
    """O primeiro nome: dentro de onde se está; senão, pelo nome em qualquer lugar."""
    if atual is not None:
        dentro = alvo.procurar_dentro(segmento, atual, home, quer_pasta=True)
        if dentro:
            return dentro
    return alvo.resolver_pasta(segmento, home)


def _dentro_de_todas(
    segmento: str, pastas: tuple[Path, ...], home: Path, quer_pasta: bool
) -> tuple[Path, ...]:
    """O item de nome `segmento` dentro de cada uma das pastas candidatas."""
    achados: list[Path] = []
    for pasta in pastas:
        for achado in alvo.procurar_dentro(segmento, pasta, home, quer_pasta):
            if achado not in achados:
                achados.append(achado)
    return tuple(achados)


def _seguir(segmentos: list[str], home: Path, atual: Path | None) -> tuple[Path, ...]:
    # Cada passo continua a partir de todas as candidatas: "leonidas barra leonidas"
    # começa em duas pastas "leonidas" e só uma delas tem outra dentro.
    achados = _comecar(segmentos[0], home, atual)
    for segmento in segmentos[1:]:
        achados = _dentro_de_todas(segmento, achados, home, quer_pasta=True)
        if not achados:
            return ()
    return achados


def resolver_pasta_falada(
    falado: str, home: Path, atual: Path | None = None
) -> tuple[Path, ...]:
    """Pasta(s) para o que foi falado: um nome ou um caminho ("downloads barra imagens")."""
    home = Path(home)
    grupos = _grupos(falado)
    if not grupos:
        return ()
    ambiguo: tuple[Path, ...] = ()
    for segmentos in _segmentacoes(grupos):
        achados = _seguir(segmentos, home, atual)
        if len(achados) == 1:
            return achados
        if len(achados) > 1 and not ambiguo:
            ambiguo = achados
    return ambiguo


def resolver_arquivo_falado(
    falado: str, home: Path, atual: Path | None = None
) -> tuple[Path, ...]:
    """Arquivo(s) para o que foi falado: um nome ou "pasta barra arquivo"."""
    home = Path(home)
    grupos = _grupos(falado)
    if not grupos:
        return ()
    nome = " ".join(grupos[-1])
    if len(grupos) > 1:
        caminho = " barra ".join(" ".join(g) for g in grupos[:-1])
        pastas = resolver_pasta_falada(caminho, home, atual)
        return _dentro_de_todas(nome, pastas, home, quer_pasta=False)
    if atual is not None:
        dentro = alvo.procurar_dentro(nome, atual, home, quer_pasta=False)
        if dentro:
            return dentro
    return alvo.resolver_arquivo(nome, home)