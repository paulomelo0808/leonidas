from pathlib import Path

SECAO = "[Desktop Entry]"


def ler_entrada(caminho: Path) -> dict[str, str]:
    dados: dict[str, str] = {}
    dentro = False
    texto = caminho.read_text(encoding="utf-8", errors="ignore")
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha.startswith("["):
            dentro = linha == SECAO
        elif dentro and "=" in linha and not linha.startswith("#"):
            chave, valor = linha.split("=", 1)
            dados.setdefault(chave.strip(), valor.strip())
    return dados