"""Gera a lista da aba Comandos do site a partir das skills registradas.

Uso: .venv/bin/python -m leonidas.memoria.gerar_comandos_site
"""
import json
from pathlib import Path

import leonidas.skills  # noqa: F401
from leonidas.interface.comandos import PERMITIDAS
from leonidas.registry import todas

ARQUIVO = Path(__file__).resolve().parents[2] / "workspace" / "comandos-dados.js"

# Skill que não estiver aqui cai em "Arquivos e pastas", o maior grupo.
TOPICOS = {
    "Programas e janelas": {"abrir_app", "abrir_aqui", "abrir_com", "fechar", "janela",
                            "app_aberto"},
    "Agenda e clima": {"agenda", "clima_agora", "clima_chuva", "clima_previsao"},
    "Computador": {"status", "ultimos_erros"},
    "Projetos e notas": {"git_status", "ler_arquivo", "projeto_estado", "buscar_notas",
                         "capacidades"},
    "Anotações": {"anotar", "desfazer_anotacao"},
    "Ajustes e assistente": {"configurar", "consultar_config", "definir_config",
                             "restaurar_config", "eco", "sair", "aviso_teste",
                             "pedidos_de_hoje"},
}


def topico(nome: str) -> str:
    if nome.startswith("spotify_"):
        return "Spotify"
    return next((t for t, nomes in TOPICOS.items() if nome in nomes), "Arquivos e pastas")


def conteudo() -> str:
    itens = [
        {
            "topico": topico(s.nome),
            # A página é pública: não leva a cidade.
            "faz": s.descricao.replace(" em Montes Claros", ""),
            "diga": s.exemplo,
            "site": s.nome in PERMITIDAS,
            "confirma": s.destrutiva,
        }
        for s in todas()
    ]
    itens.sort(key=lambda i: (i["topico"], i["diga"]))
    corpo = ",\n".join("  " + json.dumps(i, ensure_ascii=False) for i in itens)
    return f"// Gerado por leonidas.memoria.gerar_comandos_site. Não edite.\nconst COMANDOS = [\n{corpo}\n];\n"


if __name__ == "__main__":
    ARQUIVO.write_text(conteudo(), encoding="utf-8")
    print(f"Gerado: {ARQUIVO}")
