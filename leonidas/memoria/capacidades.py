"""Capacidades do Leonidas, geradas do código: skills registradas e ferramentas MCP."""
from collections.abc import Sequence

import leonidas.skills  # noqa: F401
from leonidas.registry import Skill, todas
from leonidas.texto import normalizar

LIMITE = 1800
OUTRAS = "outras"
PROPRIA = "leo_sobre"

CATEGORIAS = {
    "janelas e programas": ("abrir_app", "fechar", "janela", "app_aberto"),
    "arquivos e pastas": (
        "abrir_pasta", "abrir_arquivo", "voltar", "avancar",
        "pasta_acima", "copiar", "mover", "excluir",
    ),
    "computador": ("status",),
    "cérebro": ("anotar", "desfazer_anotacao"),
    "assistente": ("eco", "sair"),
}

Ferramentas = Sequence[tuple[str, str]]


def _agrupar() -> dict[str, list[Skill]]:
    skills = {s.nome: s for s in todas()}
    grupos = {}
    conhecidas = set()
    for categoria, nomes in CATEGORIAS.items():
        conhecidas.update(nomes)
        achadas = [skills[n] for n in nomes if n in skills]
        if achadas:
            grupos[categoria] = achadas
    resto = [s for n, s in skills.items() if n not in conhecidas]
    if resto:
        grupos[OUTRAS] = resto
    return grupos


def _linha(skill: Skill) -> str:
    extra = " Pede confirmação." if skill.destrutiva else ""
    return f"- {skill.descricao} Exemplo: “{skill.exemplo}”.{extra}"


def _consultas(ferramentas: Ferramentas) -> list[tuple[str, str]]:
    return [(n, d) for n, d in ferramentas if n != PROPRIA]


def _casa(assunto: str, categoria: str, skills: list[Skill]) -> bool:
    palavras = [p for p in normalizar(assunto).split() if len(p) >= 4]
    alvos = [normalizar(categoria)] + [s.nome.replace("_", " ") for s in skills]
    return any(p in alvo for p in palavras for alvo in alvos)


def _cortar(texto: str) -> str:
    if len(texto) <= LIMITE:
        return texto
    return texto[:LIMITE].rsplit("\n", 1)[0]


def resumo(ferramentas: Ferramentas = ()) -> str:
    partes = [
        f"{categoria}: " + ", ".join(s.nome.replace("_", " ") for s in skills)
        for categoria, skills in _agrupar().items()
    ]
    texto = "Faço por comando direto: " + "; ".join(partes) + "."
    consultas = _consultas(ferramentas)
    if consultas:
        texto += " Consultas que o Hermes faz sozinho: "
        texto += ", ".join(n for n, _ in consultas) + "."
    return texto + " Peça detalhes de um assunto, por exemplo arquivos."


def detalhe(assunto: str, ferramentas: Ferramentas = ()) -> str:
    blocos = [
        f"{categoria}:\n" + "\n".join(_linha(s) for s in skills)
        for categoria, skills in _agrupar().items()
        if _casa(assunto, categoria, skills)
    ]
    if not blocos:
        return "Não achei esse assunto. " + resumo(ferramentas)
    return _cortar("\n\n".join(blocos))


def completo(ferramentas: Ferramentas = ()) -> str:
    linhas = ["# Capacidades do Leonidas", ""]
    for categoria, skills in _agrupar().items():
        linhas += [f"## {categoria}", *(_linha(s) for s in skills), ""]
    consultas = _consultas(ferramentas)
    if consultas:
        linhas += ["## consultas do Hermes", *(f"- {n}: {d}" for n, d in consultas), ""]
    return "\n".join(linhas)


def texto(assunto: str = "", ferramentas: Ferramentas = ()) -> str:
    if not assunto.strip():
        return resumo(ferramentas)
    return detalhe(assunto, ferramentas)
