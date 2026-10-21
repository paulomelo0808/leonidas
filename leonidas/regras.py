# (padrão regex sobre o texto normalizado, nome da skill)
# Grupos nomeados viram os argumentos da skill.
REGRAS = [
    (r"^(repete|repita|diga|fale) (?P<texto>.+)$", "eco"),
    (
        r"^(abre|abra|abrir|inicia|inicie|iniciar|executa|execute) "
        r"(o |a |os |as )?(?P<nome>.+)$",
        "abrir_app",
    ),
]