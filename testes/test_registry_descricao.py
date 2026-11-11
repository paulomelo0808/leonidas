from leonidas import registry


def _registrar(nome, **extras):
    @registry.skill(nome, **extras)
    def _f():
        return "ok"

    return _f


def test_skill_guarda_descricao_e_exemplo():
    _registrar("_t_desc", descricao="Faz algo.", exemplo="faça algo")
    try:
        alvo = registry.obter("_t_desc")
        assert alvo.descricao == "Faz algo."
        assert alvo.exemplo == "faça algo"
    finally:
        registry._SKILLS.pop("_t_desc")


def test_descricao_e_exemplo_tem_padrao_vazio():
    _registrar("_t_vazio")
    try:
        alvo = registry.obter("_t_vazio")
        assert alvo.descricao == ""
        assert alvo.exemplo == ""
    finally:
        registry._SKILLS.pop("_t_vazio")


def test_todas_vem_ordenada_por_nome():
    _registrar("_t_b")
    _registrar("_t_a")
    try:
        nomes = [s.nome for s in registry.todas()]
        assert nomes == sorted(nomes)
        assert {"_t_a", "_t_b"} <= set(nomes)
    finally:
        registry._SKILLS.pop("_t_a")
        registry._SKILLS.pop("_t_b")
