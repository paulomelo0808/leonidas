"""Os testes não podem depender dos ajustes de quem roda: cada um usa uma pasta vazia."""
import pytest

from leonidas.configuracao import leitor


@pytest.fixture(autouse=True)
def ajustes_isolados(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("config")))
    leitor.atual.cache_clear()
    yield
    leitor.atual.cache_clear()
