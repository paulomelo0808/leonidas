"""Acompanha o Leo pelo terminal, como a interface fará.

Uso: .venv/bin/python -m leonidas.interface.cliente   (Ctrl+C para sair)
"""
import json

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

from leonidas import configuracao
from leonidas.interface import chave, mensagens
from leonidas.interface.servidor import ENDERECO, origens_permitidas


def main() -> None:
    porta = configuracao.atual().valor("interface.porta")
    try:
        with connect(f"ws://{ENDERECO}:{porta}", origin=origens_permitidas()[0]) as conexao:
            conexao.send(mensagens.montar("autenticar", token=chave.obter()))
            for texto in conexao:
                dados = json.loads(texto)
                print(dados["tipo"], dados.get("estado") or dados.get("texto") or dados.get("mensagem", ""))
    except KeyboardInterrupt:
        print()
    except (OSError, WebSocketException) as erro:
        print(f"Não consegui falar com o Leo: {erro}")


if __name__ == "__main__":
    main()
