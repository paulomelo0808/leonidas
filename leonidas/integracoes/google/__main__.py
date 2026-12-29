"""Uso: .venv/bin/python -m leonidas.integracoes.google autenticar | hoje | amanha"""
import sys

from leonidas.integracoes.google import agenda


def main(argumentos=None) -> int:
    comando = (argumentos if argumentos is not None else sys.argv[1:]) or [""]
    try:
        if comando[0] == "autenticar":
            agenda.autenticar()
            print("Agenda conectada.")
        elif comando[0] in ("hoje", "amanha"):
            dia = 0 if comando[0] == "hoje" else 1
            print(agenda.falar(agenda.eventos(dia), "hoje" if dia == 0 else "amanhã"))
        else:
            print(__doc__)
            return 2
    except agenda.ErroAgenda as erro:
        print(erro)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
