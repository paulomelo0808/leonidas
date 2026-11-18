"""Atalhos de voz para pastas: um apelido falado aponta para uma pasta da home."""

import json
import os
from pathlib import Path
from typing import Callable

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.raizes import dentro_da_home, pastas_conhecidas
from leonidas.texto import normalizar

MAXIMO_APELIDO = 40
# Palavras que já significam outra coisa quando ditas como pasta ou destino.
_RESERVADOS = {
    "aqui", "atual", "acima", "cima", "pai", "pasta", "pastaatual", "pastaacima",
    "pastadecima", "pastapai", "estapasta", "essapasta",
}


def _chave(apelido: str) -> str:
    """Sem acento, minúsculo e sem espaços: o Whisper junta e separa palavras."""
    return normalizar(apelido).replace(" ", "")


class Atalhos:
    """O arquivo vem de uma função, para os testes nunca tocarem no arquivo real."""

    def __init__(self, arquivo: Callable[[], Path]):
        self._arquivo = arquivo

    def _ler(self) -> dict[str, dict[str, str]]:
        try:
            dados = json.loads(Path(self._arquivo()).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(dados, dict):
            return {}
        return {
            chave: entrada
            for chave, entrada in dados.items()
            if isinstance(entrada, dict) and "nome" in entrada and "caminho" in entrada
        }

    def _gravar(self, dados: dict) -> None:
        arquivo = Path(self._arquivo())
        temporario = arquivo.with_name(arquivo.name + ".tmp")
        try:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            temporario.write_text(
                json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            os.replace(temporario, arquivo)
        except OSError as erro:
            raise ErroAcao("Não consegui salvar o atalho.") from erro

    def definir(self, apelido: str, pasta: Path, home: Path) -> Path | None:
        """Cria o atalho; devolve a pasta para onde ele apontava, se já existia."""
        apelido = " ".join(apelido.split())
        chave = _chave(apelido)
        if not chave:
            raise ErroAcao("Qual nome devo dar ao atalho?")
        if len(apelido) > MAXIMO_APELIDO:
            raise ErroAcao("Esse nome é grande demais para um atalho.")
        do_sistema = {_chave(nome) for nome in pastas_conhecidas(home)}
        if chave in _RESERVADOS or chave in do_sistema:
            raise ErroAcao(f"{apelido} já tem outro significado para mim; escolha outro nome.")
        pasta = Path(pasta)
        if not (pasta.is_dir() and dentro_da_home(pasta, home)):
            raise ErroAcao("Só faço atalho para pastas da sua pasta pessoal.")
        dados = self._ler()
        anterior = dados.get(chave)
        dados[chave] = {"nome": apelido, "caminho": str(pasta)}
        self._gravar(dados)
        return Path(anterior["caminho"]) if anterior else None

    def resolver(self, falado: str, home: Path) -> Path | None:
        """A pasta do atalho, se ele existir e a pasta ainda estiver lá."""
        entrada = self._ler().get(_chave(falado))
        if entrada is None:
            return None
        pasta = Path(entrada["caminho"])
        if pasta.is_dir() and dentro_da_home(pasta, home):
            return pasta
        return None

    def remover(self, apelido: str) -> str | None:
        """Apaga o atalho; devolve o nome dele, ou None se não existia."""
        dados = self._ler()
        entrada = dados.pop(_chave(apelido), None)
        if entrada is None:
            return None
        self._gravar(dados)
        return entrada["nome"]

    def listar(self, home: Path) -> list[tuple[str, Path]]:
        """(nome, pasta) dos atalhos cuja pasta ainda existe, em ordem alfabética."""
        achados = []
        for entrada in self._ler().values():
            pasta = Path(entrada["caminho"])
            if pasta.is_dir() and dentro_da_home(pasta, home):
                achados.append((entrada["nome"], pasta))
        return sorted(achados, key=lambda item: item[0].casefold())
