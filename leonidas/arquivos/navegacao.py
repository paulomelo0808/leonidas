"""Navegação por voz: lembra as pastas abertas e entende caminhos com "barra"."""

import itertools
import time
from pathlib import Path
from typing import Callable

from leonidas.arquivos import alvo
from leonidas import configuracao
from leonidas.banco import armazem as _armazens
from leonidas.texto import normalizar

HISTORICO_MAXIMO = 50  # pastas lembradas para o "voltar"
SEPARADOR = "barra"
MAXIMO_PALAVRAS_SEM_SEPARADOR = 6  # acima disso não tenta fatiar o nome em pastas
CHAVE = "navegacao.historico"


class Navegacao:
    """As pastas por onde o usuário passou, como o histórico de um navegador."""

    def __init__(self, relogio=time.monotonic, tempo: float | None = None,
                 armazem=None, epoca=time.time):
        self._relogio = relogio
        self._tempo_fixo = tempo
        self._armazem = armazem
        self._epoca = epoca  # relógio de parede: o monotônico zera quando o Leo reinicia
        self._carregado = False
        self._historico: list[Path] = []
        self._indice = -1
        self._desde = 0.0

    @property
    def _tempo(self) -> float:
        """O tempo dado na criação (usado nos testes) ou o do config."""
        if self._tempo_fixo is not None:
            return self._tempo_fixo
        return configuracao.atual().valor("sessao.tempo_navegacao_s")        

    def _guardado(self):
        """Onde a navegação persiste, ou None (a memória só vale enquanto o Leo roda)."""
        return self._armazem if self._armazem is not None else _armazens.padrao()

    def _carregar(self) -> None:
        guardado = self._guardado()
        if guardado is None or self._carregado:
            return
        self._carregado = True
        if self._historico:
            return
        dados = guardado.ler(CHAVE)
        try:
            historico = [Path(p) for p in dados["historico"]]
            indice = int(dados["indice"])
            idade = max(0.0, self._epoca() - float(dados["desde"]))
        except (KeyError, TypeError, ValueError):
            return
        if not historico or len(historico) > HISTORICO_MAXIMO:
            return
        if not 0 <= indice < len(historico) or idade > self._tempo:
            return
        self._historico, self._indice = historico, indice
        self._desde = self._relogio() - idade

    def _salvar(self) -> None:
        guardado = self._guardado()
        if guardado is None:
            return
        desde = self._epoca() - (self._relogio() - self._desde)
        guardado.gravar(
            CHAVE,
            {"historico": [str(p) for p in self._historico],
             "indice": self._indice, "desde": desde},
            self._tempo,
        )

    def _validar(self) -> None:
        """Esquece tudo se passou o tempo ou a pasta atual deixou de existir."""
        self._carregar()
        if not self._historico:
            return
        expirou = self._relogio() - self._desde > self._tempo
        if expirou or not self._historico[self._indice].is_dir():
            self.esquecer()

    def atual(self) -> Path | None:
        self._validar()
        return self._historico[self._indice] if self._historico else None

    def lembrar(self, pasta: Path) -> None:
        """Passa a estar em `pasta`; o que havia para avançar é descartado."""
        pasta = Path(pasta)
        self._validar()
        if self._historico and self._historico[self._indice] == pasta:
            self._desde = self._relogio()
            self._salvar()
            return
        del self._historico[self._indice + 1 :]
        self._historico.append(pasta)
        del self._historico[:-HISTORICO_MAXIMO]
        self._indice = len(self._historico) - 1
        self._desde = self._relogio()
        self._salvar()

    def _mover(self, indices, ir: Callable[[Path], None]) -> Path | None:
        for i in indices:
            if self._historico[i].is_dir():
                ir(self._historico[i])  # se falhar, o histórico fica como estava
                self._indice = i
                self._desde = self._relogio()
                self._salvar()
                return self._historico[i]
        return None

    def voltar(self, ir: Callable[[Path], None]) -> Path | None:
        """Vai para a pasta anterior do histórico (pulando as que sumiram)."""
        self._validar()
        return self._mover(range(self._indice - 1, -1, -1), ir)

    def avancar(self, ir: Callable[[Path], None]) -> Path | None:
        """Desfaz um voltar: vai para a pasta seguinte do histórico."""
        self._validar()
        return self._mover(range(self._indice + 1, len(self._historico)), ir)

    def esquecer(self) -> None:
        self._historico.clear()
        self._indice = -1
        guardado = self._guardado()
        if guardado is not None:
            guardado.apagar(CHAVE)

        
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