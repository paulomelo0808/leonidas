from leonidas.janelas.verbos import VERBOS
from leonidas.status.itens import PADRAO_ITENS

_VERBOS_JANELA = "|".join(sorted(VERBOS, key=len, reverse=True))

_LEO = r"l\.? ?[eé]\.? ?o\.?|leonidas"
_VERBO_STATUS = r"quanto|quanta|como|qual|quais|mostre|mostra|me mostre|me mostra|veja|ver"
_PREENCHE = (r"de|da|do|dos|das|o|a|os|as|e|um|uma|meu|minha|esta|estao|estou|usando|uso|"
    r"usado|usada|sendo|tenho|tem|livre|livres|no|na|em|agora|atual|ocupado|ocupada")
_ABRE = r"abre|abra|abrir"
_COPIA = r"copia|copie|copiar"
_MOVE = r"move|mova|mover"
_APAGA = (    
    r"exclui|exclua|excluir|apaga|apague|apagar|deleta|delete|deletar|"
    r"remove|remova|remover")
_ITEM = r"(?:(?:o|a|os|as) )?(?P<tipo>arquivo|pasta) "
_PARA = r" (?:para|pra) (?P<destino>.+)$"
_ANOTAR = r"anota|anote|anotar|registra|registre|registrar"
_COLOCAR = r"coloca|coloque|colocar|poe|ponha|adiciona|adicione|adicionar|salva|salve|salvar"
_NOTAS = r"decisoes|decisao|arquitetura|estado atual|proximos? passos?|proximas? etapas?"
_COPULA = r"e|sera|serao|esta|estao|vai ser|sao"
_NOTA_ANTES = r"(?:(?:a|o) )?(?:nota (?:de |do |da )?)?"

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
        rf"^(?:(?:{_ANOTAR})\b"
        rf"|(?:{_COLOCAR}) (?:em|no|na|nas|nos) {_NOTA_ANTES}(?:{_NOTAS})\b"
        r"|(?:que )?(?:decidi|decidimos)\b"
        rf"|(?:(?:o|a|os|as) )?(?:{_NOTAS})\b.*\b(?:{_COPULA})\b)"
        r"(?P<original>)",
        "anotar",
    ),
    (
        r"^(?:desfaz|desfaca|desfazer|cancela|cancele|cancelar|apaga|apague|apagar) "
        r"(?:a )?(?:ultima )?anotacao$",
        "desfazer_anotacao",
    ),
    (
        r"^(?:volta|volte|voltar)(?: (?:para )?(?:a )?(?:pasta )?anterior)?$",
        "voltar",
    ),
    (r"^(?:(?:abre|abra|abrir) )?(?:a )?pasta anterior$", "voltar"),
    (
        r"^(?:avanca|avance|avancar)"
        r"(?: (?:para )?(?:a )?(?:(?:pasta )?(?:seguinte|proxima)|(?:seguinte|proxima) pasta))?$",
        "avancar",
    ),
    (
        r"^(?:(?:abre|abra|abrir) )?(?:a )?"
        r"(?:pasta (?:seguinte|proxima)|(?:seguinte|proxima) pasta)$",
        "avancar",
    ),
    (
        r"^(?:(?:abre|abra|abrir|va|vai|ir) )?(?:(?:para|pra) )?(?:a )?"
        r"pasta (?:acima|de cima|pai|superior)$",
        "pasta_acima",
    ),
    (r"^(?:sobe|suba|subir)(?: (?:uma|um|1) (?:pasta|nivel))?$", "pasta_acima"),
    (rf"^(?:{_ABRE}) (?:(?:a|as) )?pasta (?P<nome>.+)$", "abrir_pasta"),
    (rf"^(?:{_ABRE}) (?:(?:o|os) )?arquivo (?P<nome>.+)$", "abrir_arquivo"),
    (rf"^(?:{_COPIA}) {_ITEM}(?P<nome>.+?){_PARA}", "copiar"),
    (rf"^(?:{_MOVE}) {_ITEM}(?P<nome>.+?){_PARA}", "mover"),
    (rf"^(?:{_APAGA}) {_ITEM}(?P<nome>.+)$", "excluir"),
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
        rf"^(?:{_VERBO_STATUS})(?: (?:{_PREENCHE}))* (?P<item>{PADRAO_ITENS})"
        rf"(?: (?:{_PREENCHE}|{PADRAO_ITENS}))*$",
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
