from leonidas.memoria import capacidades, gerar_capacidades


def test_capacidades_md_esta_em_dia():
    esperado = capacidades.completo(gerar_capacidades.ferramentas_mcp())
    atual = gerar_capacidades.DESTINO.read_text(encoding="utf-8")
    assert atual == esperado, (
        "Capacidades.md desatualizado: rode "
        ".venv/bin/python -m leonidas.memoria.gerar_capacidades"
    )
