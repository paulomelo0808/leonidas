"""Que expressão do rosto combina com o resultado de um comando."""

# Skills que fazem algo no computador; consultas (status, clima...) ficam de fora.
ACOES = frozenset({
    "abrir_app", "fechar", "janela",
    "abrir_pasta", "abrir_arquivo", "copiar", "mover", "excluir",
})


def escolher(skill, resposta: str, sucesso: bool):
    """Devolve "confuso", "feliz" ou None."""
    if resposta.lower().startswith("não entendi"):
        return "confuso"
    if sucesso and skill in ACOES:
        return "feliz"
    return None