from leonidas.confirmacao import Gerente, Pergunta

NAO_E_COMANDO = lambda _t: False  # noqa: E731
E_COMANDO = lambda _t: True  # noqa: E731


def _pergunta():
    return Pergunta(
        "De qual projeto?",
        lambda t: "Anotei." if "biovox" in t.lower() else None,
    )


def test_resposta_certa_resolve_e_limpa_a_pendencia():
    g = Gerente()
    g.registrar(_pergunta())
    assert g.resolver("BIOVOX", NAO_E_COMANDO) == "Anotei."
    assert g.resolver("biovox", NAO_E_COMANDO) is None


def test_nao_entendida_repete_uma_vez_e_depois_cancela():
    g = Gerente()
    g.registrar(_pergunta())
    assert g.resolver("xis", NAO_E_COMANDO) == "Não entendi. De qual projeto?"
    assert g.resolver("xis", NAO_E_COMANDO) == "Cancelado."
    assert g.resolver("biovox", NAO_E_COMANDO) is None


def test_comando_novo_descarta_a_pergunta():
    g = Gerente()
    g.registrar(_pergunta())
    assert g.resolver("feche o Chrome", E_COMANDO) is None
    assert g.resolver("biovox", NAO_E_COMANDO) is None


def test_cancela_cancela():
    g = Gerente()
    g.registrar(_pergunta())
    assert g.resolver("cancela", NAO_E_COMANDO) == "Cancelado."


def test_para_o_projeto_nao_cancela():
    g = Gerente()
    g.registrar(_pergunta())
    assert g.resolver("para o biovox", NAO_E_COMANDO) == "Anotei."


def test_pergunta_expira():
    agora = [0.0]
    g = Gerente(validade=15.0, relogio=lambda: agora[0])
    g.registrar(_pergunta())
    agora[0] = 16.0
    assert g.resolver("biovox", NAO_E_COMANDO) is None