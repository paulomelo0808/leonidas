from leonidas.janelas.verbos import VERBOS

_VERBOS_JANELA = "|".join(sorted(VERBOS, key=len, reverse=True))

REGRAS = [
    (
        r"^(sair|sai|desligar|desliga|desligue|encerrar|encerra|encerre|parar|pare)"
        r"(?: (?:o |a )?(?:assistente|leonidas|leo))?$",
        "sair",
    ),
    (
        r"^(fecha|feche|fechar) (?:o |a )?(?:assistente|leonidas|leo)$",
        "sair",
    ),
    (r"^(repete|repita|diga|fale) (?P<texto>.+)$", "eco"),
    (
        r"^(abre|abra|abrir|inicia|inicie|iniciar|executa|execute) "
        r"(o |a |os |as )?(?P<nome>.+)$",
        "abrir_app",
    ),
    (
        rf"^(?P<acao>{_VERBOS_JANELA})"
        r"(?: (?:(?:o|a|os|as) )?(?P<alvo>.+))?$",
        "janela",
    ),
    (
        r"^(fecha|feche|fechar) (?:(?:o|a|os|as) )?(?P<alvo>.+)$",
        "fechar",
    ),
]
