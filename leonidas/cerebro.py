"""Ponte com o Hermes Agent (perfil leo) para frases que nenhuma regra reconhece."""
import logging
import shutil
import subprocess

logger = logging.getLogger(__name__)

PERFIL = "leo"
TOOLSETS = "leonidas"
LIMITE_TEXTO = 500
TIMEOUT_S = 90
ATIVO = True  # os testes desligam para não chamar o Hermes de verdade


def perguntar(texto: str) -> str | None:
    """Envia uma frase livre ao Hermes e devolve a resposta, ou None se falhar."""
    if not ATIVO:
        return None
    executavel = shutil.which("hermes")
    pergunta = texto.strip()[:LIMITE_TEXTO]
    if executavel is None or not pergunta:
        return None
    comando = [executavel, "-p", PERFIL, "-t", TOOLSETS, f"--oneshot={pergunta}"]
    try:
        resultado = subprocess.run(
            comando, capture_output=True, text=True, timeout=TIMEOUT_S, check=False
        )
    except (OSError, subprocess.SubprocessError):
        logger.exception("Falha ao chamar o Hermes")
        return None
    resposta = resultado.stdout.strip()
    if resultado.returncode != 0 or not resposta:
        logger.warning(
            "Hermes sem resposta (código %s): %s",
            resultado.returncode,
            resultado.stderr.strip()[:200],
        )
        return None
    return resposta
