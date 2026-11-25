import unittest

from leonidas.dispositivo.display import Display, com_conversa, com_estado, limpar, falar_com_rosto


class PortaFalsa:
    def __init__(self, falha=False):
        self.escrito = []
        self.in_waiting = 0
        self.fechada = False
        self.falha = falha

    def write(self, dados):
        if self.falha:
            raise OSError("cabo solto")
        self.escrito.append(dados.decode())

    def read(self, n):
        return b""

    def close(self):
        self.fechada = True


def criar(abrir, tempo):
    return Display(porta="/dev/ttyFALSA", abrir=abrir,
                   dormir=lambda s: None, relogio=lambda: tempo[0])


class TestDisplay(unittest.TestCase):
    def test_estado_envia_comando(self):
        porta = PortaFalsa()
        criar(lambda c: porta, [1000.0]).estado("falando")
        self.assertEqual(porta.escrito, ["E:falando\n"])

    def test_estado_invalido_e_ignorado(self):
        porta = PortaFalsa()
        criar(lambda c: porta, [1000.0]).estado("dançando")
        self.assertEqual(porta.escrito, [])

    def test_tela_limpa_acentos_e_separador(self):
        porta = PortaFalsa()
        criar(lambda c: porta, [1000.0]).tela("Previsão", "Hoje | 23°C\nSol")
        self.assertEqual(porta.escrito, ["T:Previsao|Hoje 23C Sol\n"])

    def test_limite_de_tamanho(self):
        self.assertEqual(limpar("a" * 100, 10), "a" * 10)

    def test_sem_porta_nao_levanta(self):
        def abrir(caminho):
            raise OSError("sem permissão")
        criar(abrir, [1000.0]).estado("ouvindo")

    def test_falha_desconecta_e_reconecta_depois_do_intervalo(self):
        tempo = [1000.0]
        ruim, boa = PortaFalsa(falha=True), PortaFalsa()
        portas = [ruim, boa]
        display = criar(lambda c: portas.pop(0), tempo)

        display.estado("ouvindo")      # abre a porta ruim, a escrita falha
        self.assertTrue(ruim.fechada)
        display.estado("falando")      # ainda dentro dos 10 s: não tenta abrir
        self.assertEqual(portas, [boa])

        tempo[0] = 1011.0
        display.estado("pensando")     # reconecta na porta boa
        self.assertEqual(boa.escrito, ["E:pensando\n"])

    def test_com_estado_marca_antes_de_chamar(self):
        ordem = []

        class D:
            def estado(self, nome):
                ordem.append(("estado", nome))

        envolvida = com_estado(D(), "falando", lambda x: ordem.append(("fala", x)))
        envolvida("oi")
        self.assertEqual(ordem, [("estado", "falando"), ("fala", "oi")])

    def test_com_conversa_mostra_o_que_ouviu_e_a_resposta(self):
        telas = []

        class D:
            def tela(self, titulo, texto):
                telas.append((titulo, texto))

        envolvida = com_conversa(D(), lambda texto: texto.upper())
        self.assertEqual(envolvida("oi"), "OI")
        self.assertEqual(telas, [("> oi", "Pensando..."), ("> oi", "OI")])

    def test_com_conversa_mostra_a_mensagem_da_excecao_e_repassa(self):
        telas = []

        class D:
            def tela(self, titulo, texto):
                telas.append((titulo, texto))

        def encerra(texto):
            raise ValueError("Ate logo")

        with self.assertRaises(ValueError):
            com_conversa(D(), encerra)("tchau")
        self.assertEqual(telas[-1], ("> tchau", "Ate logo"))

    def test_repouso_envia_os_tres_campos(self):
        porta = PortaFalsa()
        criar(lambda c: porta, [1000.0]).repouso("qua 25/11", "11:35", "23")
        self.assertEqual(porta.escrito, ["R:qua 25/11|11:35|23\n"])

    def test_expressoes_novas_sao_aceitas(self):
        porta = PortaFalsa()
        display = criar(lambda c: porta, [1000.0])
        for nome in ("feliz", "confuso", "dormindo"):
            display.estado(nome)
        self.assertEqual(
            porta.escrito, ["E:feliz\n", "E:confuso\n", "E:dormindo\n"]
        )
        
    def test_falar_com_rosto_mostra_a_expressao_depois_da_fala(self):
        ordem = []

        class D:
            def estado(self, nome):
                ordem.append(("estado", nome))

        envolvida = falar_com_rosto(
            D(), lambda t: ordem.append(("fala", t)), lambda: "feliz"
        )
        envolvida("oi")
        self.assertEqual(
            ordem, [("estado", "falando"), ("fala", "oi"), ("estado", "feliz")]
        )

    def test_falar_com_rosto_sem_expressao_nao_manda_nada_a_mais(self):
        ordem = []

        class D:
            def estado(self, nome):
                ordem.append(nome)

        falar_com_rosto(D(), lambda t: None, lambda: None)("oi")
        self.assertEqual(ordem, ["falando"])

if __name__ == "__main__":
    unittest.main()