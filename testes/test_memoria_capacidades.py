from leonidas import registry
from leonidas.memoria import capacidades

def test_resumo_lista_categorias():
    texto = capacidades.resumo()
    assert "arquivos e pastas" in texto


def test_detalhe_de_arquivos_traz_exemplo_e_confirmacao():
    texto = capacidades.detalhe("arquivos")
    assert "copie o arquivo" in texto
    assert "Pede confirmação." in texto


def test_detalhe_pelo_nome_da_skill():
    assert "feche o Chrome" in capacidades.detalhe("fechar")


def test_assunto_desconhecido_volta_ao_resumo():
    texto = capacidades.detalhe("xyzabc")
    assert texto.startswith("Não achei esse assunto.")
    assert "arquivos e pastas" in texto


def test_texto_sem_assunto_e_o_resumo():
    assert capacidades.texto("  ") == capacidades.resumo()


def test_completo_traz_o_exemplo_de_toda_skill():
    texto = capacidades.completo()
    for skill in registry.todas():
        assert skill.exemplo in texto, skill.nome


def test_skill_fora_das_categorias_cai_em_outras():
    @registry.skill("_t_nova", descricao="Faz algo novo.", exemplo="faça o novo")
    def _f():
        return "ok"

    try:
        assert "faça o novo" in capacidades.detalhe("outras")
    finally:
        registry._SKILLS.pop("_t_nova")
