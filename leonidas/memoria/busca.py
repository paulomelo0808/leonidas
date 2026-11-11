"""Busca por texto nas notas do vault, trecho a trecho."""
import re
from pathlib import Path

from leonidas.memoria.notas import corpo, listar_notas, sem_acentos, vault

MAX_TRECHOS = 5
TAMANHO_TRECHO = 300
PARADAS = {
    "que", "com", "para", "qual", "quais", "como", "uma", "uns", "dos", "das",
    "sobre", "pelo", "pela", "nos", "nas", "esta", "esse", "essa", "isso",
    "onde", "quando", "tem", "foi", "ser", "sua", "seu",
}
_BLOCOS = re.compile(r"\n\s*\n|\n(?=#{1,6} )")


def _termos(consulta: str) -> list[str]:
    palavras = re.findall(r"[a-z0-9]+", sem_acentos(consulta))
    # 6 letras como "raiz" aproxima plurais e conjugações (autentic = autenticação)
    return sorted({p[:6] for p in palavras if len(p) >= 3 and p not in PARADAS})


def _pontuar(termos: list[str], texto: str) -> int:
    alvo = sem_acentos(texto)
    return sum(1 for t in termos if t in alvo)


def _trechos(base: Path, termos: list[str]):
    for caminho in listar_notas(base):
        for bloco in _BLOCOS.split(corpo(caminho)):
            bloco = bloco.strip()
            nota = _pontuar(termos, bloco) if bloco else 0
            if nota:
                yield nota + _pontuar(termos, caminho.stem), caminho, bloco


def _linha(caminho: Path, base: Path, bloco: str) -> str:
    rel = caminho.relative_to(base).with_suffix("")
    trecho = " ".join(bloco.split())
    if len(trecho) > TAMANHO_TRECHO:
        trecho = trecho[:TAMANHO_TRECHO].rstrip() + "…"
    return f"- {rel.as_posix()}: {trecho}"


def texto(consulta: str, raiz: Path | None = None) -> str:
    base = vault(raiz)
    termos = _termos(consulta)
    if not termos:
        return "Diga o que devo procurar no cérebro."
    if not base.is_dir():
        return "Não achei o cérebro do Leonidas."
    achados = sorted(_trechos(base, termos), key=lambda t: (-t[0], str(t[1])))
    if not achados:
        return f"Não achei nada sobre {consulta.strip()} no cérebro."
    linhas = [_linha(c, base, b) for _, c, b in achados[:MAX_TRECHOS]]
    return "Trechos encontrados:\n" + "\n".join(linhas)
