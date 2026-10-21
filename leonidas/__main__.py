from leonidas.despacho import processar


def main() -> None:
    while True:
        texto = input("> ").strip()
        if texto == "sair":
            break
        print(processar(texto))


if __name__ == "__main__":
    main()