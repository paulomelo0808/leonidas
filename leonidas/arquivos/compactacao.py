"""Compactar em zip e extrair zip ou tar, só na home, sem sobrescrever e com limite."""

import os
import shutil
import tarfile
import tempfile
import zipfile
import zlib
from pathlib import Path

from leonidas.arquivos.acoes import ErroAcao
from leonidas.arquivos.raizes import dentro_da_home
from leonidas.arquivos import acoes, historico

LIMITE = 500 * 1024 * 1024  # bytes; acima disso não é tarefa para fazer por voz
_TAR = (".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz", ".tar")


def _mb(limite: int) -> str:
    return f"{limite // (1024 * 1024)} MB"


def _verificar(caminho: Path, home: Path) -> None:
    if not dentro_da_home(caminho, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not caminho.exists():
        raise ErroAcao(f"{caminho.name} não existe mais.")


def _comum(item: Path) -> bool:
    """Arquivo ou pasta de verdade; links e itens especiais ficam de fora."""
    return not item.is_symlink() and (item.is_file() or item.is_dir())


def tamanho(caminho: Path) -> int:
    """Bytes de um arquivo ou de tudo que há numa pasta (links não contam)."""
    caminho = Path(caminho)
    if caminho.is_file():
        return caminho.stat().st_size
    total = 0
    for raiz, _pastas, arquivos in os.walk(caminho):
        for nome in arquivos:
            item = Path(raiz) / nome
            try:
                if _comum(item):
                    total += item.stat().st_size
            except OSError:
                continue
    return total


def _incluir(zip_: zipfile.ZipFile, origem: Path) -> None:
    raiz_zip = Path(origem.name)
    zip_.write(origem, raiz_zip)  # o arquivo, ou a pasta em si (mesmo vazia)
    if origem.is_file():
        return
    for raiz, pastas, arquivos in os.walk(origem):
        raiz = Path(raiz)
        pastas[:] = [p for p in pastas if _comum(raiz / p)]
        for nome in [*pastas, *arquivos]:
            item = raiz / nome
            if _comum(item):
                zip_.write(item, raiz_zip / item.relative_to(origem))


def compactar(origem: Path, home: Path, limite: int = LIMITE) -> Path:
    """Cria <nome>.zip ao lado do original; links simbólicos ficam de fora."""
    origem, home = Path(origem), Path(home)
    _verificar(origem, home)
    if tamanho(origem) > limite:
        raise ErroAcao(
            f"{origem.name} passa de {_mb(limite)}; é grande demais para compactar por voz."
        )
    base = origem.stem if origem.is_file() else origem.name
    destino = origem.parent / f"{base}.zip"
    if destino.exists() or destino.is_symlink():
        raise ErroAcao(f"Já existe {destino.name} em {origem.parent.name}.")
    parcial = destino.with_name(destino.name + ".parcial")
    try:
        with zipfile.ZipFile(parcial, "w", zipfile.ZIP_DEFLATED) as zip_:
            _incluir(zip_, origem)
        parcial.rename(destino)
    except OSError as erro:
        parcial.unlink(missing_ok=True)
        raise ErroAcao(f"Não consegui compactar {origem.name}.") from erro
    historico.HISTORICO.registrar(
        acoes.entrada_do_criado(
            destino,
            home,
            f"Desfazer: mandar {destino.name}, que acabei de criar, para a lixeira?",
            f"Mandei {destino.name} para a lixeira.",
        )
    )
    return destino


def _tipo(arquivo: Path) -> str | None:
    nome = arquivo.name.lower()
    if nome.endswith(".zip"):
        return "zip"
    if nome.endswith(_TAR):
        return "tar"
    return None


def _nome_da_pasta(arquivo: Path) -> str:
    for sufixo in (".zip", *_TAR):
        if arquivo.name.lower().endswith(sufixo):
            return arquivo.name[: -len(sufixo)]
    return arquivo.stem


def _extrair_para(arquivo: Path, tipo: str, pasta: Path, limite: int) -> None:
    depois = "ocuparia mais de {} depois de extraído; é grande demais para extrair por voz."
    if tipo == "zip":
        with zipfile.ZipFile(arquivo) as zip_:
            if sum(i.file_size for i in zip_.infolist()) > limite:
                raise ErroAcao(f"{arquivo.name} " + depois.format(_mb(limite)))
            zip_.extractall(pasta)  # o zipfile já tira ".." e caminhos absolutos
        return
    with tarfile.open(arquivo) as tar_:
        membros = tar_.getmembers()
        if sum(m.size for m in membros if m.isfile()) > limite:
            raise ErroAcao(f"{arquivo.name} " + depois.format(_mb(limite)))
        tar_.extractall(pasta, members=membros, filter="data")


def extrair(arquivo: Path, home: Path, limite: int = LIMITE) -> Path:
    """Extrai para uma pasta nova ao lado do arquivo; nunca mistura nem sobrescreve."""
    arquivo, home = Path(arquivo), Path(home)
    _verificar(arquivo, home)
    tipo = _tipo(arquivo)
    if tipo is None or not arquivo.is_file():
        raise ErroAcao(f"Não sei extrair {arquivo.name}; só zip e tar.")
    if arquivo.stat().st_size > limite:
        raise ErroAcao(
            f"{arquivo.name} passa de {_mb(limite)}; é grande demais para extrair por voz."
        )
    destino = arquivo.parent / (_nome_da_pasta(arquivo) or "extraido")
    if destino.exists() or destino.is_symlink():
        raise ErroAcao(f"Já existe {destino.name} em {arquivo.parent.name}.")
    try:
        temporaria = Path(tempfile.mkdtemp(prefix=".leo-extrair-", dir=arquivo.parent))
    except OSError as erro:
        raise ErroAcao(f"Não consegui extrair {arquivo.name}.") from erro
    try:
        _extrair_para(arquivo, tipo, temporaria, limite)
        temporaria.chmod(0o755)
        temporaria.rename(destino)
    except ErroAcao:
        shutil.rmtree(temporaria, ignore_errors=True)
        raise
    except (
        OSError, EOFError, RuntimeError, NotImplementedError,
        zlib.error, zipfile.BadZipFile, tarfile.TarError,
    ) as erro:
        shutil.rmtree(temporaria, ignore_errors=True)
        raise ErroAcao(f"Não consegui extrair {arquivo.name}.") from erro
    historico.HISTORICO.registrar(
        acoes.entrada_do_criado(
            destino,
            home,
            f"Desfazer: mandar a pasta {destino.name}, que acabei de extrair, para a lixeira?",
            f"Mandei a pasta {destino.name} para a lixeira.",
        )
    )
    return destino