"""Copiar, mover, criar, renomear e lixeira, só dentro da home e sem sobrescrever."""

import shutil
import subprocess
from pathlib import Path

from leonidas.arquivos import historico
from leonidas.arquivos.raizes import dentro_da_home, pastas_conhecidas

TEMPO_LIXEIRA = 30  # segundos


class ErroAcao(Exception):
    """Falha esperada: a mensagem já é a resposta para o usuário."""


class ErroConflito(ErroAcao):
    """O destino já tem um item com esse nome."""


def _verificar_origem(origem: Path, home: Path) -> None:
    if not dentro_da_home(origem, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not origem.exists() and not origem.is_symlink():
        raise ErroAcao(f"{origem.name} não existe mais.")
    protegidos = {Path(home).resolve()}
    protegidos |= {p.resolve() for p in pastas_conhecidas(home).values()}
    if origem.resolve() in protegidos:
        raise ErroAcao(f"{origem.name} é uma pasta principal; não mexo nela.")


def _destino(origem: Path, pasta: Path, home: Path) -> Path:
    if not dentro_da_home(pasta, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not pasta.is_dir():
        raise ErroAcao(f"A pasta {pasta.name} não existe.")
    destino = pasta / origem.name
    if destino.exists() or destino.is_symlink():
        raise ErroConflito(f"Já existe {origem.name} em {pasta.name}.")
    if origem.is_dir() and pasta.resolve().is_relative_to(origem.resolve()):
        raise ErroAcao("Não posso colocar uma pasta dentro dela mesma.")
    return destino


def _sem_historico(funcao, *argumentos):
    """Roda uma operação sem registrá-la: é o próprio desfazer que a executa."""
    with historico.HISTORICO.pausado():
        return funcao(*argumentos)


def _tem_conteudo(caminho: Path) -> bool:
    try:
        if caminho.is_dir():
            return any(caminho.iterdir())
        return caminho.stat().st_size > 0
    except OSError:
        return False


def entrada_do_criado(
    caminho: Path, home: Path, pergunta: str, sucesso: str, so_se_vazio: bool = False
) -> historico.Entrada:
    """Desfazer algo que o Leo criou: mandar para a lixeira, que tem volta."""
    caminho, home = Path(caminho), Path(home)

    def desfazer() -> None:
        if so_se_vazio and _tem_conteudo(caminho):
            raise ErroAcao(f"{caminho.name} já tem conteúdo; não desfiz.")
        _sem_historico(lixeira, caminho, home)

    return historico.Entrada(pergunta, sucesso, desfazer)


def copiar(origem: Path, pasta: Path, home: Path) -> Path:
    origem, pasta, home = Path(origem), Path(pasta), Path(home)
    _verificar_origem(origem, home)
    destino = _destino(origem, pasta, home)
    try:
        if origem.is_dir():
            shutil.copytree(origem, destino, symlinks=True)
        else:
            shutil.copy2(origem, destino)
    except OSError as erro:
        raise ErroAcao(f"Não consegui copiar {origem.name}.") from erro
    historico.HISTORICO.registrar(
        entrada_do_criado(
            destino,
            home,
            f"Desfazer a cópia de {origem.name}: mandar a cópia, da pasta {pasta.name}, para a lixeira?",
            f"Mandei a cópia {destino.name} para a lixeira.",
        )
    )
    return destino


def mover(origem: Path, pasta: Path, home: Path) -> Path:
    origem, pasta, home = Path(origem), Path(pasta), Path(home)
    _verificar_origem(origem, home)
    destino = _destino(origem, pasta, home)
    try:
        shutil.move(str(origem), str(destino))
    except OSError as erro:
        raise ErroAcao(f"Não consegui mover {origem.name}.") from erro
    de_onde = origem.parent

    def desfazer() -> None:
        _sem_historico(mover, destino, de_onde, home)

    historico.HISTORICO.registrar(
        historico.Entrada(
            f"Desfazer: mover {destino.name} de volta para {de_onde.name}?",
            f"Voltei {destino.name} para {de_onde.name}.",
            desfazer,
        )
    )
    return destino


def _nome_valido(nome: str) -> str:
    nome = nome.strip()
    if not nome or nome in {".", ".."} or "/" in nome or "\x00" in nome:
        raise ErroAcao("Esse nome não serve para arquivo ou pasta.")
    if nome.startswith("."):
        raise ErroAcao("Não crio nem renomeio para nomes ocultos.")
    if len(nome.encode()) > 255:
        raise ErroAcao("Esse nome é grande demais.")
    return nome


def _novo_caminho(nome: str, pasta: Path, home: Path) -> Path:
    nome = _nome_valido(nome)
    if not dentro_da_home(pasta, home):
        raise ErroAcao("Só mexo em arquivos da sua pasta pessoal.")
    if not pasta.is_dir():
        raise ErroAcao(f"A pasta {pasta.name} não existe.")
    novo = pasta / nome
    if novo.exists() or novo.is_symlink():
        raise ErroAcao(f"Já existe {nome} em {pasta.name}.")
    return novo


def criar_pasta(nome: str, pasta: Path, home: Path) -> Path:
    pasta, home = Path(pasta), Path(home)
    novo = _novo_caminho(nome, pasta, home)
    try:
        novo.mkdir()
    except OSError as erro:
        raise ErroAcao(f"Não consegui criar {novo.name}.") from erro
    historico.HISTORICO.registrar(
        entrada_do_criado(
            novo,
            home,
            f"Desfazer: mandar a pasta {novo.name}, que acabei de criar, para a lixeira?",
            f"Mandei a pasta {novo.name} para a lixeira.",
            so_se_vazio=True,
        )
    )
    return novo


def criar_arquivo(nome: str, pasta: Path, home: Path) -> Path:
    pasta, home = Path(pasta), Path(home)
    novo = _novo_caminho(nome, pasta, home)
    try:
        novo.touch(exist_ok=False)
    except OSError as erro:
        raise ErroAcao(f"Não consegui criar {novo.name}.") from erro
    historico.HISTORICO.registrar(
        entrada_do_criado(
            novo,
            home,
            f"Desfazer: mandar o arquivo {novo.name}, que acabei de criar, para a lixeira?",
            f"Mandei o arquivo {novo.name} para a lixeira.",
            so_se_vazio=True,
        )
    )
    return novo


def renomear(origem: Path, novo_nome: str, home: Path) -> Path:
    origem, home = Path(origem), Path(home)
    _verificar_origem(origem, home)
    destino = _novo_caminho(novo_nome, origem.parent, home)
    try:
        origem.rename(destino)
    except OSError as erro:
        raise ErroAcao(f"Não consegui renomear {origem.name}.") from erro
    antigo = origem.name

    def desfazer() -> None:
        _sem_historico(renomear, destino, antigo, home)

    historico.HISTORICO.registrar(
        historico.Entrada(
            f"Desfazer: voltar {destino.name} para o nome {antigo}?",
            f"Voltei o nome para {antigo}.",
            desfazer,
        )
    )
    return destino


def lixeira(origem: Path, home: Path, rodar=subprocess.run) -> None:
    """Manda para a lixeira do GNOME (recuperável); nunca apaga de vez."""
    origem, home = Path(origem), Path(home)
    _verificar_origem(origem, home)
    try:
        resultado = rodar(
            ["gio", "trash", "--", str(origem)],
            capture_output=True,
            timeout=TEMPO_LIXEIRA,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise ErroAcao(f"Não consegui mandar {origem.name} para a lixeira.") from erro
    if resultado.returncode != 0:
        raise ErroAcao(f"Não consegui mandar {origem.name} para a lixeira.")

    def desfazer() -> None:
        from leonidas.arquivos import lixeira as cesto  # import tardio: ele usa este módulo

        item = next((i for i in cesto.listar(home) if i.original == origem), None)
        if item is None:
            raise ErroAcao(f"Não achei {origem.name} na lixeira.")
        _sem_historico(cesto.recuperar, item, home)

    historico.HISTORICO.registrar(
        historico.Entrada(
            f"Desfazer: recuperar {origem.name}, da pasta {origem.parent.name}, da lixeira?",
            f"Recuperei {origem.name}.",
            desfazer,
        )
    )