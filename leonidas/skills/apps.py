from leonidas.apps.busca import buscar
from leonidas.apps.indice import App, obter_indice
from leonidas.apps.lancador import lancar
from leonidas.registry import skill


def _encontrar(nome: str) -> App | None:
    app = buscar(nome, obter_indice())
    if app is None:
        # Pode ser um programa recém-instalado: recarrega e tenta de novo.
        obter_indice.cache_clear()
        app = buscar(nome, obter_indice())
    return app


@skill(
    "abrir_app",
    parametros=("nome",),
    descricao="Abre um programa instalado no computador.",
    exemplo="abra o Zed",
)
def abrir_app(nome: str) -> str:
    app = _encontrar(nome)
    if app is None:
        return f"Não encontrei um programa chamado {nome}."
    if not lancar(app):
        return f"Não consegui abrir {app.nome}."
    return f"Abrindo {app.nome}."