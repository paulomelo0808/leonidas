"""Escolha do microfone no PipeWire, sem depender da fonte padrão do sistema."""
import json
import logging
import os
import subprocess
import time

logger = logging.getLogger(__name__)

PREFERENCIA_PADRAO = "analog"  # trecho do node.name; muda com a variável LEONIDAS_FONTE
ESPERA_FONTE_S = 8.0  # espera a entrada aparecer antes de reiniciar o WirePlumber
ESPERA_APOS_REINICIO_S = 10.0
INTERVALO_S = 1.0
INTERVALO_ESPERA_S = 5.0  # sem entrada nenhuma: tenta de novo, sem reiniciar outra vez
TIMEOUT_COMANDO_S = 5
TIMEOUT_REINICIO_S = 15


class SemPipeWire(Exception):
    """O pw-dump não está instalado."""


def _numero(valor) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def escolher_fonte(objetos: list[dict], preferencia: str = PREFERENCIA_PADRAO):
    """(id, node.name) da melhor entrada real cujo nome contém a preferência."""
    candidatas = []
    for objeto in objetos:
        if objeto.get("type") != "PipeWire:Interface:Node":
            continue
        props = (objeto.get("info") or {}).get("props") or {}
        nome = props.get("node.name", "")
        if props.get("media.class") != "Audio/Source" or not nome.startswith("alsa_input."):
            continue
        if preferencia.lower() not in nome.lower():
            continue
        candidatas.append((_numero(props.get("priority.session")), objeto["id"], nome))
    if not candidatas:
        return None
    _, id_, nome = max(candidatas)
    return id_, nome


def _listar() -> list[dict]:
    try:
        resultado = subprocess.run(
            ["pw-dump"], capture_output=True, text=True, timeout=TIMEOUT_COMANDO_S, check=False
        )
    except FileNotFoundError as erro:
        raise SemPipeWire from erro
    except subprocess.SubprocessError:
        return []
    try:
        return json.loads(resultado.stdout or "[]")
    except json.JSONDecodeError:
        return []


def _reiniciar_wireplumber() -> None:
    try:
        subprocess.run(
            ["systemctl", "--user", "restart", "wireplumber"],
            timeout=TIMEOUT_REINICIO_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        logger.exception("Falha ao reiniciar o WirePlumber")


def _definir_padrao(id_: int) -> None:
    try:
        subprocess.run(
            ["wpctl", "set-default", str(id_)], timeout=TIMEOUT_COMANDO_S, check=False
        )
    except (OSError, subprocess.SubprocessError):
        logger.exception("Falha ao definir a fonte padrão")


def _procurar(preferencia, listar, espera_s, dormir, relogio):
    limite = relogio() + espera_s
    while True:
        fonte = escolher_fonte(listar(), preferencia)
        if fonte or relogio() >= limite:
            return fonte
        dormir(INTERVALO_S)


def aguardar_fonte(
    preferencia: str | None = None,
    listar=_listar,
    reiniciar=_reiniciar_wireplumber,
    definir=_definir_padrao,
    dormir=time.sleep,
    relogio=time.monotonic,
) -> str | None:
    """Deixa a entrada escolhida como fonte padrão e devolve o nome dela.

    Sem entrada nenhuma (o WirePlumber pode subir com a placa só em modo de saída),
    reinicia o WirePlumber uma vez e depois fica esperando, sem reiniciar de novo.
    Devolve None se o pw-dump não existir: aí vale a fonte padrão do sistema.
    """
    preferencia = preferencia or os.environ.get("LEONIDAS_FONTE", PREFERENCIA_PADRAO)
    try:
        fonte = _procurar(preferencia, listar, ESPERA_FONTE_S, dormir, relogio)
        if fonte is None:
            logger.error("Nenhuma entrada de áudio com %r; reiniciando o WirePlumber.", preferencia)
            reiniciar()
            fonte = _procurar(preferencia, listar, ESPERA_APOS_REINICIO_S, dormir, relogio)
        if fonte is None:
            logger.error("Sem microfone %r; aguardando a entrada aparecer.", preferencia)
            while fonte is None:
                dormir(INTERVALO_ESPERA_S)
                fonte = escolher_fonte(listar(), preferencia)
    except SemPipeWire:
        logger.warning("pw-dump não encontrado; usando a fonte padrão do sistema.")
        return None
    id_, nome = fonte
    definir(id_)
    return nome