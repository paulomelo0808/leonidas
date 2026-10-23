from leonidas.janelas.verbos import VERBOS
from leonidas.status.itens import PADRAO_ITENS

_VERBOS_JANELA = "|".join(sorted(VERBOS, key=len, reverse=True))

_LEO = r"l\.? ?[eé]\.? ?o\.?|leonidas"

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
    (
        r"^(repete|repita|diga|fale) (?P<texto>.+)$",
        "eco",
    ),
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
    (
        r"^(?:quanto|quanta|como|qual|quais|mostre|mostra|me mostre|me mostra|veja|ver)\b"
        rf".*?\b(?P<item>{PADRAO_ITENS})\b",
        "status",
    ),
    (
        r"^(?:o |a |minha |meu )?"
        rf"(?P<item>internet|conex[aã]o|{_LEO}) (?:est[aá] )?funcionando$",
        "status",
    ),
    (
        r"^(?:verifique|verifica|verificar|confira|confere|conferir|veja|ve) se "
        r"(?:(?:o|a|os|as) )?(?P<nome>.+?) est[aá] (?:aberto|aberta|rodando)$",
        "app_aberto",
    ),
]
