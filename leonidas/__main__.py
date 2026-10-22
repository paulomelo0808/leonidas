import logging

from leonidas.despacho import processar
from leonidas.encerrar import Encerrar


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        while True:
            texto = input("> ").strip()
            if texto:
                print(processar(texto))
    except Encerrar as despedida:
        print(despedida)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()