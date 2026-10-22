from leonidas.janelas.verbos import VERBOS

_VERBOS_JANELA = "|".join(sorted(VERBOS, key=len, reverse=True))

# (padrão regex sobre o texto normalizado, nome da skill)
# Grupos nomeados viram os argumentos da skill.
REGRAS = [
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