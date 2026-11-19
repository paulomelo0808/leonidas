"""Wake word "Ei Léo": espera a ativação em um fluxo de áudio."""
from collections.abc import Callable, Iterator
from pathlib import Path
from leonidas import configuracao

import numpy as np

PASTA_MODELO = Path.home() / ".local/share/leonidas/wakeword"
LIMIAR_VERIFICADOR = 0.10
BLOCO_S = 0.08  # 1280 amostras a 16 kHz, o que o openWakeWord espera
AMOSTRAS_BLOCO = 1280
BLOCOS_DE_SILENCIO = 20  # cerca de 1,6 s para esvaziar a memória do modelo

Predizer = Callable[[np.ndarray], float]


def aguardar_ativacao(
    blocos: Iterator[bytes], prever: Predizer, limiar: float | None = None
) -> float | None:
    """Consome blocos até a nota passar do limiar e a devolve; None se o áudio acabar."""
    if limiar is None:
        limiar = configuracao.atual().valor("voz.wake_limiar")
    for dados in blocos:
        nota = prever(np.frombuffer(dados, dtype=np.int16))
        if nota >= limiar:
            return nota
    return None


def esvaziar(prever: Predizer, blocos: int = BLOCOS_DE_SILENCIO) -> None:
    """Alimenta silêncio para o modelo esquecer a fala anterior (evita reativar sozinho)."""
    silencio = np.zeros(AMOSTRAS_BLOCO, dtype=np.int16)
    for _ in range(blocos):
        prever(silencio)


def criar_predizer(pasta: Path = PASTA_MODELO) -> Predizer:
    from openwakeword.model import Model  # tardio: só quem escuta paga o custo

    modelo = Model(
        wakeword_models=[str(pasta / "leo.onnx")],
        custom_verifier_models={"leo": str(pasta / "verificador_leo.pkl")},
        custom_verifier_threshold=LIMIAR_VERIFICADOR,
        inference_framework="onnx",
    )

    def prever(audio: np.ndarray) -> float:
        return float(modelo.predict(audio).get("leo", 0.0))

    return prever
