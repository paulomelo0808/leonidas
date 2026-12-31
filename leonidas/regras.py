from leonidas.janelas.verbos import VERBOS
from leonidas.status.itens import PADRAO_ITENS
from leonidas.configuracao.frases import regras as regras_configuracao
from leonidas.integracoes.spotify.frases import regras as regras_spotify

_VERBOS_JANELA = "|".join(sorted(VERBOS, key=len, reverse=True))


# ============================================================
# IDENTIFICAÇÃO DO ASSISTENTE
# ============================================================

_LEO = r"l\.? ?[eé]\.? ?o\.?|leonidas"


# ============================================================
# CONSULTA DE STATUS DO SISTEMA
# ============================================================

_VERBO_STATUS = (
    r"quanto|quanta|como|qual|quais|"
    r"mostre|mostra|me mostre|me mostra|veja|ver"
)

_PREENCHE = (
    r"de|da|do|dos|das|o|a|os|as|e|um|uma|"
    r"meu|minha|esta|estao|estou|usando|uso|"
    r"usado|usada|sendo|tenho|tem|livre|livres|"
    r"no|na|em|agora|atual|ocupado|ocupada"
)


# ============================================================
# OPERAÇÕES COM ARQUIVOS E PASTAS
# ============================================================

# Abrir
_ABRE = r"abre|abra|abrir"

# Copiar
_COPIA = r"copia|copie|copiar"

# Mover
_MOVE = r"move|mova|mover"

# Excluir
_APAGA = (
    r"exclui|exclua|excluir|"
    r"apaga|apague|apagar|"
    r"deleta|delete|deletar|"
    r"remove|remova|remover"
)

# Criar
_CRIA = r"cria|crie|criar"

# Renomear
_RENOMEIA = r"renomeia|renomeie|renomear"

_TAMANHO = r"quanto (?:ocupa|pesa)|qual (?:e )?o tamanho"
_ESTA = r"(?:(?:d?esta|d?essa|da|a) pasta(?: atual)?|aqui)"
_QUANTOS = r"quantos (?:arquivos|itens) (?:tem|ha|existem)"
_NESTA = r"(?:(?:na|nesta|nessa) pasta(?: atual)?|aqui)"
_TODOS = r"(?:todos|todas) (?:(?:os|as) )?(?P<categoria>\w+)"


# ============================================================
# LIXEIRA E RECUPERAÇÃO
# ============================================================

# Esvaziar lixeira
_ESVAZIA = r"esvazia|esvazie|esvaziar"

# Recuperar arquivos
_RECUPERA = r"recupera|recupere|recuperar"

# Identificação do último item excluído
_ULTIMO = (
    r"(?:(?:o|a) )?(?:ultimo|ultima)(?: (?:arquivo|pasta|item))?"
    r"(?: (?:excluido|excluida|apagado|apagada))?(?: da lixeira)?"
)


# ============================================================
# COMPACTAÇÃO E EXTRAÇÃO
# ============================================================

_COMPACTA = r"compacta|compacte|compactar"

_EXTRAI = (
    r"extrai|extraia|extrair|"
    r"descompacta|descompacte|descompactar"
)


# ============================================================
# ESTRUTURA DOS COMANDOS DE ARQUIVOS
# ============================================================

# Identificação do tipo de item
_ITEM = r"(?:(?:o|a|os|as) )?(?P<tipo>arquivo|pasta) "

# Identificação do destino
_PARA = r" (?:para|pra) (?P<destino>.+)$"


# ============================================================
# ANOTAÇÕES E REGISTROS
# ============================================================

# Verbos para registrar informações
_ANOTAR = (
    r"anota|anote|anotar|"
    r"registra|registre|registrar"
)

# Verbos para adicionar ou salvar informações
_COLOCAR = (
    r"coloca|coloque|colocar|"
    r"poe|ponha|"
    r"adiciona|adicione|adicionar|"
    r"salva|salve|salvar"
)

# Categorias de anotações reconhecidas
_NOTAS = (
    r"decisoes|decisao|"
    r"arquitetura|"
    r"estado atual|"
    r"proximos? passos?|"
    r"proximas? etapas?"
)

# Verbos de ligação
_COPULA = (
    r"e|sera|serao|"
    r"esta|estao|"
    r"vai ser|sao"
)

# Estrutura para identificação de notas
_NOTA_ANTES = (
    r"(?:(?:a|o) )?(?:nota (?:de |do |da )?)?"
)


REGRAS = [
    # ============================================================
    # GIT, ARQUIVOS, PROJETOS E NOTAS (só leitura)
    # ============================================================
    (r"^(?:git status|(?:(?:qual (?:e )?)?o )?(?:status|estado) do git)"
     r"(?: (?:do|da|de)(?: projeto)? (?P<projeto>.+))?$", "git_status"),
    (r"^(?:leia|le|ler) (?:o )?arquivo (?P<nome>.+?)(?: (?:da|na) pasta (?P<pasta>.+))?$",
     "ler_arquivo"),
    (r"^(?:como (?:esta|anda|ta) o|(?:qual (?:e )?)?o estado do|o que falta no) projeto "
     r"(?P<projeto>.+)$", "projeto_estado"),
    (r"^o que (?:eu )?(?:anotei|decidi) sobre (?P<consulta>.+)$", "buscar_notas"),
    (r"^(?:procure|procura|busque|busca) (?P<consulta>.+) (?:nas (?:minhas )?notas|no cerebro)$",
     "buscar_notas"),
    (r"^o que (?:e que )?(?:voce )?(?:consegue|sabe|pode) fazer$", "capacidades"),
    # ============================================================
    # AGENDA DO GOOGLE (antes das outras: "tenho" aparece em várias)
    # ============================================================
    (
        r"^o que (?:e que )?(?:eu )?tenho(?: (?:marcado|para fazer|pra fazer))?"
        r"(?: (?:para|pra))? (?P<quando>hoje|amanha)$",
        "agenda",
    ),
    (
        r"^(?:(?:mostre|mostra|ver|qual|como) (?:e |esta |ta )?)?(?:a )?minha agenda"
        r"(?: (?:de|para|pra))?(?: (?P<quando>hoje|amanha))?$",
        "agenda",
    ),
    (
        r"^(?:(?:quais|que)(?: sao)?(?: os)?(?: meus)? compromissos(?: (?:eu )?tenho)?"
        r"|(?:eu )?tenho (?:algum )?compromissos?|meus compromissos)"
        r"(?: (?:de|para|pra))?(?: (?P<quando>hoje|amanha))?$",
        "agenda",
    ),

    # ============================================================
    # CONFIGURAÇÕES POR VOZ (antes do eco: "fale mais devagar" não é para repetir)
    # ============================================================
    *regras_configuracao(),
    # Consultas ao histórico por voz
    (
        r"^(?:(?:quais|me diz|me diga|me fala|me fale|mostra|mostre|fala|fale|diz|diga)"
        r"(?: (?:foram|sao))?(?: os)? )?(?:ultim|proxim)[oa]s (?:erros|falhas)$",
        "ultimos_erros",
    ),
    (
        r"^(?:o que|quais comandos) (?:deu errado|falhou|falharam)(?: hoje)?$",
        "ultimos_erros",
    ),
    (
        r"^(?:o que|quais comandos|quais pedidos) (?:eu )?(?:ja )?"
        "(?:pedi|pedir|fiz|falei|mandei|disse)(?: hoje)?$",
        "pedidos_de_hoje",
    ),

    # ============================================================
    # CLIMA E PREVISÃO DO TEMPO
    # ============================================================
    (
        r"^(?:vai|ira) (?:chover|ter chuva)(?: (?P<quando>hoje|amanha))?$",
        "clima_chuva",
    ),
    (
        r"^(?:(?:qual|como) (?:e |esta |ta )?)?(?:a )?previsao(?: do tempo)?"
        r"(?: (?:para|pra|de))?(?: (?P<quando>hoje|amanha))?$",
        "clima_previsao",
    ),
    (
        r"^como vai (?:estar|ficar) o tempo(?: (?P<quando>hoje|amanha))?$",
        "clima_previsao",
    ),
    (
        r"^(?:como (?:esta|ta) (?:o )?tempo(?: (?:agora|hoje|la fora))?"
        r"|que tempo (?:esta fazendo|faz)(?: agora)?"
        r"|(?:qual|que) (?:e )?(?:a )?temperatura(?: (?:agora|atual|la fora|hoje))?"
        r"|que temperatura (?:esta fazendo|faz)(?: agora)?"
        r"|quantos graus (?:esta fazendo|faz)(?: agora| la fora)?)$",
        "clima_agora",
    ),

# ============================================================
    # SPOTIFY
    # ============================================================
    *regras_spotify(),

    # ============================================================
    # AVISOS NO CELULAR (ntfy)
    # ============================================================
    
    (
        r"^(?:manda|mande|envia|envie) (?:um |uma )?(?:aviso|teste|notificacao)"
        r"(?: de teste)? (?:pro|para(?: o)?|pra|no) (?:meu )?celular$",
        "aviso_teste",
    ),

    # ============================================================
    # ENCERRAMENTO DO ASSISTENTE
    # ============================================================
    (
        r"^(sair|sai|desligar|desliga|desligue|encerrar|encerra|encerre|parar|pare)"
        r"(?: (?:o |a )?(?:assistente|leonidas|leo))?$",
        "sair",
    ),
    (
        r"^(fecha|feche|fechar) (?:o |a )?(?:assistente|leonidas|leo)$",
        "sair",
    ),

    # ============================================================
    # REPETIÇÃO DE TEXTO
    # ============================================================
    (
        r"^(repete|repita|diga|fale) (?P<texto>.+)$",
        "eco",
    ),

    # ============================================================
    # ANOTAÇÕES E MEMÓRIA
    # ============================================================
    (
        rf"^(?:(?:{_ANOTAR})\b"
        rf"|(?:{_COLOCAR}) (?:em|no|na|nas|nos) {_NOTA_ANTES}(?:{_NOTAS})\b"
        r"|(?:que )?(?:decidi|decidimos)\b"
        rf"|(?:(?:o|a|os|as) )?(?:{_NOTAS})\b.*\b(?:{_COPULA})\b)"
        r"(?P<original>)",
        "anotar",
    ),
    (
        r"^(?:desfa[cz]\w*|cancela|cancele|cancelar|apaga|apague|apagar) "
        r"(?:a )?(?:ultima )?a?notacao$",
        "desfazer_anotacao",
    ),

    # ============================================================
    # NAVEGAÇÃO ENTRE PASTAS
    # ============================================================
    # Voltar
    (
        r"^(?:volta|volte|voltar)(?: (?:para )?(?:a )?(?:pasta )?anterior)?$",
        "voltar",
    ),
    (
        r"^(?:(?:abre|abra|abrir) )?(?:a )?pasta anterior$",
        "voltar",
    ),

    # Avançar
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

    # Subir para a pasta superior
    (
        r"^(?:(?:abre|abra|abrir|va|vai|ir) )?(?:(?:para|pra) )?(?:a )?"
        r"pasta (?:acima|de cima|pai|superior)$",
        "pasta_acima",
    ),
    (
        r"^(?:sobe|suba|subir)(?: (?:uma|um|1) (?:pasta|nivel))?$",
        "pasta_acima",
    ),

    (rf"^(?:{_ABRE}) {_ITEM}(?P<resto>.+ (?:no|na|nos|nas|com|em) .+)$", "abrir_com"),

    # ============================================================
    # GERENCIAMENTO DE ARQUIVOS E PASTAS
    # ============================================================
    # Abrir
    (
        rf"^(?:{_ABRE}) (?:(?:a|as) )?pasta (?P<nome>.+)$",
        "abrir_pasta",
    ),
    (
        rf"^(?:{_ABRE}) (?:(?:o|os) )?arquivo (?P<nome>.+)$",
        "abrir_arquivo",
    ),

    # Copiar e mover
    (
        rf"^(?:{_COPIA}) {_ITEM}(?P<nome>.+?){_PARA}",
        "copiar",
    ),
    (
        rf"^(?:{_MOVE}) {_ITEM}(?P<nome>.+?){_PARA}",
        "mover",
    ),

    # Excluir
    (
        rf"^(?:{_APAGA}) {_ITEM}(?P<nome>.+)$",
        "excluir",
    ),

    # Criar
    (
        rf"^(?:{_CRIA}) (?:(?:um|uma|a|o) )?(?:(?:novo|nova) )?(?P<tipo>pasta|arquivo) .+(?P<original>)$",
        "criar",
    ),

    # Renomear
    (
        rf"^(?:{_RENOMEIA}) {_ITEM}(?P<nome>.+?) (?:para|pra) .+(?P<original>)$",
        "renomear",
    ),

    # ============================================================
    # LIXEIRA E RECUPERAÇÃO
    # ============================================================
    (
        rf"^(?:{_ABRE}) (?:a )?lixeira$",
        "abrir_lixeira",
    ),
    (
        rf"^(?:{_ESVAZIA}) (?:a )?lixeira$",
        "esvaziar_lixeira",
    ),
    (
        rf"^(?:{_RECUPERA}) {_ULTIMO}$",
        "recuperar_ultimo",
    ),
    (
        r"^(?:desfaz|desfaca|desfazer) (?:a )?(?:ultima )?exclusao$",
        "recuperar_ultimo",
    ),

    # ============================================================
    # COMPACTAÇÃO E EXTRAÇÃO
    # ============================================================
    (
        rf"^(?:{_COMPACTA}) {_ITEM}(?P<nome>.+)$",
        "compactar",
    ),
    (
        rf"^(?:{_EXTRAI}) (?:(?:o|os) )?arquivo (?P<nome>.+)$",
        "extrair",
    ),

    (r"^(?:esquece|esqueca|esquecer) (?:(?:a|essa|esta) )?(?:pasta(?: atual)?|navegacao)$", "esquecer_pasta"),

    (rf"^(?:{_ABRE}) (?:(?:o|a) )?(?!(?:pasta|arquivo) )(?P<app>.+?) aqui$", "abrir_aqui"),
    (rf"^(?:{_COPIA}) (?:o )?caminho(?: (?:da |desta |dessa )?(?:pasta )?(?:atual|aqui))?$", "copiar_caminho_atual"),
    (rf"^(?:{_COPIA}) (?:o )?caminho (?:d[aeo]s? )?{_ITEM}(?P<nome>.+)$", "copiar_caminho"),
    (rf"^(?:{_TAMANHO}) {_ESTA}$", "tamanho_atual"),
    (rf"^(?:{_TAMANHO}) (?:d[aeo]s? )?{_ITEM}(?P<nome>.+)$", "tamanho"),
    (rf"^{_QUANTOS} {_NESTA}$", "contar_atual"),
    (rf"^{_QUANTOS} (?:na|em) pasta (?P<nome>.+)$", "contar"),
    (rf"^onde (?:esta|fica|ficam) {_ITEM}(?P<nome>.+)$", "onde_esta"),

    (rf"^(?:chama|chame|chamar|salva|salve|salvar) (?:(?:esta|essa|a) )?pasta(?: atual)? (?:de|como) (?P<apelido>.+)$", "criar_atalho"),
    (r"^(?:esquece|esqueca|esquecer|apaga|apague|apagar|remove|remova|remover) (?:o )?atalho (?P<apelido>.+)$", "esquecer_atalho"),
    (r"^(?:quais|liste|lista|listar)(?: sao)?(?: (?:os|meus|os meus))? atalhos(?: (?:que )?eu tenho)?$", "listar_atalhos"),
    (r"^(?:desfaz|desfaca|desfazer) (?:(?:(?:a|essa|esta) )?(?:ultima )?(?:acao|operacao|alteracao)|isso)$", "desfazer_acao"),

    (rf"^(?:{_MOVE}) {_TODOS} (?P<origem>.+?){_PARA}", "mover_lote"),
    (rf"^(?:{_COPIA}) {_TODOS} (?P<origem>.+?){_PARA}", "copiar_lote"),
    # ============================================================
    # ABERTURA DE APLICATIVOS
    # ============================================================
    (
        r"^(abre|abra|abrir|inicia|inicie|iniciar|executa|execute) "
        r"(o |a |os |as )?(?P<nome>.+)$",
        "abrir_app",
    ),

    # ============================================================
    # CONTROLE DE JANELAS
    # ============================================================
    (
        rf"^(?P<acao>{_VERBOS_JANELA})"
        r"(?: (?:(?:o|a|os|as) )?(?P<alvo>.+))?$",
        "janela",
    ),
    (
        r"^(fecha|feche|fechar) (?:(?:o|a|os|as) )?(?P<alvo>.+)$",
        "fechar",
    ),

    # ============================================================
    # CONSULTA DE STATUS DO SISTEMA
    # ============================================================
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

    # ============================================================
    # VERIFICAÇÃO DE APLICATIVOS EM EXECUÇÃO
    # ============================================================
    (
        r"^(?:verifique|verifica|verificar|confira|confere|conferir|veja|ve) se "
        r"(?:(?:o|a|os|as) )?(?P<nome>.+?) est[aá] (?:aberto|aberta|rodando)$",
        "app_aberto",
    ),
]
