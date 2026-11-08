"""Navega na mesma janela do Arquivos (Nautilus) em vez de abrir uma nova a cada pasta."""

import subprocess
import time
from pathlib import Path
from typing import Callable

from leonidas.arquivos.acoes import ErroAcao
from leonidas.janelas.listagem import Janela, id_ativo, listar_janelas

TENTATIVAS_JANELA_NOVA = 30
INTERVALO_JANELA_NOVA = 0.1  # segundos entre as tentativas de ver a janela nova
TEMPO_COMANDO = 5  # segundos
TENTATIVAS_FOCO = 10
INTERVALO_FOCO = 0.1  # segundos entre as conferências de foco
FOCO = "foco"  # passo: conferir que a janela mesmo está em foco antes de digitar


def e_arquivos(janela: Janela) -> bool:
    """O wmctrl mostra a classe como "org.gnome.Nautilus.Org.gnome.Nautilus"."""
    return "nautilus" in janela.wm_class.lower()


def passos(id_janela: str, pasta: Path):
    """Comandos (listas), pausas (segundos) e a conferência de foco até a pasta."""
    yield ["wmctrl", "-i", "-a", id_janela]  # traz a janela para a frente
    yield 0.2
    yield FOCO  # sem foco, as teclas iriam para outro programa
    yield ["xdotool", "key", "--clearmodifiers", "ctrl+l"]  # barra de endereço
    yield 0.15
    yield ["xdotool", "type", "--clearmodifiers", "--delay", "5", "--", str(pasta)]
    yield 0.1
    # Apaga o trecho que o autocompletar possa ter sugerido depois do nome.
    yield ["xdotool", "key", "--clearmodifiers", "Delete"]
    yield ["xdotool", "key", "--clearmodifiers", "Return"]


def _rodar(comando: list[str]) -> bool:
    try:
        subprocess.run(
            comando,
            check=True,
            timeout=TEMPO_COMANDO,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


class JanelaArquivos:
    """Reaproveita a janela do Arquivos que o Leonidas abriu (ou a que está em foco)."""

    def __init__(
        self,
        abrir_nova: Callable[[Path], None],
        listar=listar_janelas,
        ativo=id_ativo,
        rodar=_rodar,
        dormir=time.sleep,
    ):
        self._abrir_nova = abrir_nova
        self._listar = listar
        self._ativo = ativo
        self._rodar = rodar
        self._dormir = dormir
        self._id: str | None = None

    def _ids_arquivos(self) -> list[str]:
        return [j.id for j in self._listar() if e_arquivos(j)]

    def _para_reusar(self, ids: list[str]) -> str | None:
        if self._id in ids:
            return self._id
        ativa = self._ativo()
        return ativa if ativa in ids else None

    def _achar_a_nova(self, antes: list[str]) -> str | None:
        for _ in range(TENTATIVAS_JANELA_NOVA):
            try:
                novas = [i for i in self._ids_arquivos() if i not in antes]
            except (OSError, subprocess.SubprocessError):
                return None
            if novas:
                return novas[-1]
            self._dormir(INTERVALO_JANELA_NOVA)
        return None

    def _com_foco(self, id_janela: str) -> bool:
        for _ in range(TENTATIVAS_FOCO):
            if self._ativo() == id_janela:
                return True
            self._dormir(INTERVALO_FOCO)
        return False

    def _navegar(self, id_janela: str, pasta: Path) -> None:
        for passo in passos(id_janela, pasta):
            if isinstance(passo, float):
                self._dormir(passo)
            elif passo == FOCO:
                if not self._com_foco(id_janela):
                    raise ErroAcao("Não consegui trazer o Arquivos para a frente.")
            elif not self._rodar(passo):
                raise ErroAcao("Não consegui navegar na janela do Arquivos.")

    def ir_para(self, pasta: Path) -> None:
        pasta = Path(pasta)
        try:
            antes = self._ids_arquivos()
        except (OSError, subprocess.SubprocessError):
            self._abrir_nova(pasta)  # sem como ver as janelas: abre uma nova
            return
        alvo = self._para_reusar(antes)
        if alvo is None:
            self._abrir_nova(pasta)
            self._id = self._achar_a_nova(antes)
            return
        self._id = alvo
        self._navegar(alvo, pasta)