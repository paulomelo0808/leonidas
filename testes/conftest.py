import pytest

from leonidas import cerebro


@pytest.fixture(autouse=True)
def _sem_hermes_real(monkeypatch):
    """Nenhum teste chama o Hermes de verdade, a menos que ele mesmo reative."""
    monkeypatch.setattr(cerebro, "ATIVO", False)
