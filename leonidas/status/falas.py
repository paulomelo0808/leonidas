def _n(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


def falar_ram(d):
    return (f"Você está usando {_n(d['usada'])} de {_n(d['total'], 0)} gigas de memória, "
            f"{_n(d['percentual'], 0)} por cento.")


def falar_cpu(d):
    return f"A CPU está com {_n(d['percentual'], 0)} por cento de uso."


def falar_disco(d):
    return f"Você tem {_n(d['livre'], 0)} gigas livres, de {_n(d['total'], 0)} no total."


def falar_internet(d):
    return "A internet está funcionando." if d["ok"] else "Estou sem conexão com a internet."


def falar_ip(d):
    if not d["ip"]:
        return "Não consegui descobrir o endereço de IP."
    return "O IP do computador é " + " ponto ".join(d["ip"].split(".")) + "."


def falar_processos(d):
    partes = [f"{nome}, {_n(pct, 0)} por cento" for nome, pct in d["top"]]
    return "Os que mais usam memória são: " + "; ".join(partes) + "."


def falar_leo(d):
    return "Estou funcionando normalmente." if d["ativo"] else "O serviço do Leonidas não está ativo."


def falar_erros(d):
    n = len(d["linhas"])
    if n == 0:
        return "Não encontrei erros recentes."
    return f"Encontrei {n} erros recentes. A última mensagem foi: {d['linhas'][-1][:120]}"


def falar_app(nome, d):
    return f"O {nome} está aberto." if d["aberto"] else f"O {nome} não está aberto."