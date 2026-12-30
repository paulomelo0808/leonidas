import json
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from leonidas import registry
from leonidas.interface import chave, mensagens, servidor
from leonidas.interface.estado import Publicador

ORIGEM = "https://exemplo.test"


class TestChave(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / "sub" / "interface.token"

    def test_cria_uma_vez_e_so_o_dono_le(self):
        primeiro = chave.obter(self.arquivo)
        self.assertGreaterEqual(len(primeiro), chave.TAMANHO_MINIMO)
        self.assertEqual(chave.obter(self.arquivo), primeiro)
        self.assertEqual(stat.S_IMODE(self.arquivo.stat().st_mode), 0o600)

    def test_arquivo_vazio_vira_token_novo(self):
        self.arquivo.parent.mkdir()
        self.arquivo.write_text("\n")
        self.assertGreaterEqual(len(chave.obter(self.arquivo)), chave.TAMANHO_MINIMO)


class TestOrigens(unittest.TestCase):
    def test_padrao_e_substituicao(self):
        self.assertEqual(servidor.origens_permitidas({}), servidor.ORIGENS_PADRAO)
        self.assertEqual(
            servidor.origens_permitidas(
                {"LEONIDAS_INTERFACE_ORIGENS": "http://a.test/, http://b.test"}),
            ("http://a.test", "http://b.test"),
        )


class TestServidor(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        arquivo = Path(pasta.name) / "interface.token"
        self.token = chave.obter(arquivo)
        self.publicador = Publicador()
        self.servidor = servidor.Servidor(
            self.publicador, porta=0, origens=(ORIGEM,), arquivo_token=arquivo)
        self.assertTrue(self.servidor.iniciar())
        self.addCleanup(self.servidor.parar)

    def _conectar(self, origem=ORIGEM, **extras):
        return connect(
            f"ws://127.0.0.1:{self.servidor.porta}", origin=origem,
            open_timeout=3, close_timeout=1, **extras)

    def _ler(self, conexao):
        return json.loads(conexao.recv(timeout=3))

    def test_informa_o_estado_atual_e_as_mudancas(self):
        self.publicador.publicar("processando")
        with self._conectar() as conexao:
            conexao.send(mensagens.montar("autenticar", token=self.token))
            ola = self._ler(conexao)
            self.assertEqual((ola["v"], ola["tipo"], ola["estado"]), (1, "ola", "processando"))
            self.publicador.publicar("falando")
            aviso = self._ler(conexao)
            self.assertEqual((aviso["tipo"], aviso["estado"]), ("estado", "falando"))

    def test_entrega_historico_e_conversa_nova(self):
        processar = self.publicador.conversa(lambda texto: f"Ouvi {texto}")
        processar("antes")
        with self._conectar() as conexao:
            conexao.send(mensagens.montar("autenticar", token=self.token))
            [item] = self._ler(conexao)["historico"]
            self.assertEqual((item["texto"], item["resposta"]), ("antes", "Ouvi antes"))
            processar("depois")
            pedido, resposta = self._ler(conexao), self._ler(conexao)
        self.assertEqual((pedido["tipo"], pedido["texto"]), ("transcricao", "depois"))
        self.assertEqual((resposta["tipo"], resposta["texto"]), ("resposta", "Ouvi depois"))
        self.assertEqual(pedido["id"], resposta["id"])

    def _autenticar(self, conexao):
        conexao.send(mensagens.montar("autenticar", token=self.token))
        self._ler(conexao)

    def test_consulta_digitada_responde(self):
        with mock.patch.object(registry, "executar", return_value="Tudo livre."), \
                self._conectar() as conexao:
            self._autenticar(conexao)
            conexao.send(mensagens.montar("comando", texto="mostre a memória"))
            pedido, resposta = self._ler(conexao), self._ler(conexao)
        self.assertEqual((pedido["origem"], pedido["texto"]), ("web", "mostre a memória"))
        self.assertEqual(resposta["texto"], "Tudo livre.")

    def test_comando_com_o_leo_ocupado_nao_roda(self):
        self.publicador.publicar("ouvindo")
        with mock.patch.object(registry, "executar") as executar, self._conectar() as conexao:
            self._autenticar(conexao)
            conexao.send(mensagens.montar("comando", texto="mostre a memória"))
            self.assertEqual(self._ler(conexao)["codigo"], "ocupado")
        executar.assert_not_called()

    def test_entrega_os_dados_do_inicio(self):
        self.servidor._coletar = lambda: {"clima": None, "pc": {"cpu": 5}}
        with self._conectar() as conexao:
            self._autenticar(conexao)
            conexao.send(mensagens.montar("painel"))
            resposta = self._ler(conexao)
        self.assertEqual((resposta["tipo"], resposta["pc"]), ("painel", {"cpu": 5}))

    def test_nao_executa_comando(self):
        with self._conectar() as conexao:
            conexao.send(mensagens.montar("autenticar", token=self.token))
            self._ler(conexao)
            conexao.send(mensagens.montar("comando", texto="sair"))
            self.assertEqual(self._ler(conexao)["codigo"], "nao_permitido")

    def test_recusa_origem_errada_ou_ausente(self):
        for origem in ("https://outro.test", None):
            with self.subTest(origem=origem), self.assertRaises(InvalidStatus):
                self._conectar(origem)

    def test_recusa_host_de_outro_nome(self):
        import socket

        with socket.create_connection(("127.0.0.1", self.servidor.porta), timeout=3) as tomada:
            tomada.sendall((
                "GET / HTTP/1.1\r\nHost: malicioso.test\r\nUpgrade: websocket\r\n"
                "Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                f"Sec-WebSocket-Version: 13\r\nOrigin: {ORIGEM}\r\n\r\n").encode())
            self.assertIn(b"403", tomada.recv(200))

    def test_recusa_token_errado_ou_mensagem_estranha(self):
        for primeira in (mensagens.montar("autenticar", token="x" * 43), "oi", "[1]",
                         mensagens.montar("autenticar", token="çãõ")):
            with self.subTest(primeira=primeira), self._conectar() as conexao:
                conexao.send(primeira)
                self.assertEqual(self._ler(conexao)["codigo"], "nao_autorizado")
                with self.assertRaises(ConnectionClosed):
                    conexao.recv(timeout=3)

    def test_porta_ocupada_so_desliga_a_interface(self):
        outro = servidor.Servidor(
            self.publicador, porta=self.servidor.porta, origens=(ORIGEM,),
            arquivo_token=self.servidor._arquivo_token)
        with self.assertLogs("leonidas.interface.servidor", "WARNING"):
            self.assertFalse(outro.iniciar())


if __name__ == "__main__":
    unittest.main()
