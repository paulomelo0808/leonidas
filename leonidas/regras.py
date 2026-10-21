# (padrão regex sobre o texto normalizado, nome da skill)
# Grupos nomeados viram os argumentos da skill.
REGRAS = [
    (r"^(repete|repita|diga|fale) (?P<texto>.+)$", "eco"),
]