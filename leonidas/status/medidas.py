import shutil
import socket
import subprocess
from collections import defaultdict

import psutil

SERVICO_LEO = "leonidas.service"  # ajuste se o nome do serviço novo for outro


def ram():
    m = psutil.virtual_memory()
    return {"usada": m.used / 2**30, "total": m.total / 2**30, "percentual": m.percent}


def cpu():
    return {"percentual": psutil.cpu_percent(interval=0.5)}


def disco():
    d = shutil.disk_usage("/")
    return {"livre": d.free / 2**30, "total": d.total / 2**30}


def internet():
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=2).close()
        return {"ok": True}
    except OSError:
        return {"ok": False}


def ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # não envia nada, só descobre a interface
            return {"ip": s.getsockname()[0]}
    except OSError:
        return {"ip": None}


def processos(qtd=3):
    por_nome = defaultdict(float)
    for p in psutil.process_iter(["name", "memory_percent"]):
        por_nome[p.info["name"]] += p.info["memory_percent"] or 0.0
    ranking = sorted(por_nome.items(), key=lambda x: x[1], reverse=True)
    return {"top": [(nome, pct) for nome, pct in ranking[:qtd]]}


def leo():
    r = subprocess.run(["systemctl", "--user", "is-active", SERVICO_LEO],
                       capture_output=True, text=True)
    return {"ativo": r.stdout.strip() == "active"}


def erros_leo(qtd=5):
    r = subprocess.run(["journalctl", "--user", "-u", SERVICO_LEO, "-p", "err",
                        "-n", str(qtd), "--no-pager", "-o", "cat"],
                       capture_output=True, text=True)
    linhas = [l for l in r.stdout.splitlines() if l.strip()]
    return {"linhas": linhas}


def app_aberto(nome_processo):
    abertos = {p.info["name"].lower() for p in psutil.process_iter(["name"])}
    return {"aberto": nome_processo.lower() in abertos}