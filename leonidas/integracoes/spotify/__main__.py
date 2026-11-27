"""Teste manual do Spotify: python -m leonidas.integracoes.spotify <comando>."""

import sys

from .autenticacao import ErroSpotify
from .cliente import SpotifyCliente

AJUDA = """Uso: python -m leonidas.integracoes.spotify <comando> [argumento]

  autenticar            abre o navegador e autoriza a conta (só na 1ª vez)
  dispositivos          lista os dispositivos Spotify disponíveis
  atual                 mostra a música que está tocando
  tocar [música]        retoma a reprodução ou toca a música pesquisada
  pausar | proxima | anterior
  volume <0-100>
"""


def main(argumentos: list[str]) -> int:
    if not argumentos:
        print(AJUDA)
        return 1

    comando, resto = argumentos[0], " ".join(argumentos[1:])

    try:
        spotify = SpotifyCliente()

        if comando == "autenticar":
            spotify.autenticar()
        elif comando == "dispositivos":
            for d in spotify.dispositivos():
                ativo = "*" if d.get("is_active") else " "
                print(f"{ativo} {d.get('name')} ({d.get('type')})")
        elif comando == "atual":
            print(spotify.descrever_atual() or "Nada tocando.")
        elif comando == "tocar":
            if resto:
                faixa = spotify.tocar_faixa(resto)
                print(f"Tocando: {faixa['name']}")
            else:
                spotify.tocar()
        elif comando == "pausar":
            spotify.pausar()
        elif comando == "proxima":
            spotify.proxima()
        elif comando == "anterior":
            spotify.anterior()
        elif comando == "volume":
            spotify.definir_volume(int(resto))
        else:
            print(AJUDA)
            return 1
    except (ErroSpotify, ValueError) as erro:
        print(f"Erro: {erro}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
