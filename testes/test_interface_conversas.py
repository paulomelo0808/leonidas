import json
import tempfile
import unittest
from pathlib import Path

from websockets.sync.client import connect

from leonidas.banco import abrir, conversas
from leonidas.interface import chave, mensagens, servidor
from leonidas.interface.estado import Publicador

ORIGEM = "https://exemplo.test"


class TestMensagem(unittest.TestCase):
    def test_aceita_so_campos_validos(self):
        ler = mensagens.conversas_pedidas
        self.assertEqual(ler(mensagens.montar("conversas")), ("", None))
        self.assertEqual(ler(mensagens.montar("conversas", termo="git", antes_de=3)), ("git", 3))
        for campos in ({"termo": 1}, {"termo": "a" * 101}, {"antes_de": True},
                       {"antes_de": "3"}, {"antes_de": 0}, {"antes_de": 2**70}):
            self.assertIsNone(ler(mensagens.montar("conversas", **campos)), campos)


class TestConsultaPeloServidor(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        banco = Path(pasta.name) / "leonidas.db"
        con = abrir(banco)
        for numero in range(25):
            conversas.guardar(con, "voz", f"pedido {numero}", "Feito.")
        con.close()
        arquivo = Path(pasta.name) / "interface.token"
        self.token = chave.obter(arquivo)
        self.servidor = servidor.Servidor(
            Publicador(), porta=0, origens=(ORIGEM,), arquivo_token=arquivo,
            consultar=lambda termo, antes: conversas.pagina(termo, antes, caminho=banco),
            apagar=lambda numero: conversas.apagar_uma(numero, caminho=banco))
        self.assertTrue(self.servidor.iniciar())
        self.addCleanup(self.servidor.parar)

    def pedir(self, conexao, **campos):
        conexao.send(mensagens.montar("conversas", **campos))
        return json.loads(conexao.recv(timeout=3))

    def test_pagina_e_busca(self):
        with connect(f"ws://127.0.0.1:{self.servidor.porta}", origin=ORIGEM,
                     open_timeout=3, close_timeout=1) as conexao:
            conexao.send(mensagens.montar("autenticar", token=self.token))
            conexao.recv(timeout=3)
            primeira = self.pedir(conexao)
            segunda = self.pedir(conexao, antes_de=primeira["itens"][-1]["id"])
            busca = self.pedir(conexao, termo="pedido 7")
        self.assertEqual((len(primeira["itens"]), primeira["mais"]), (20, True))
        self.assertEqual((len(segunda["itens"]), segunda["mais"]), (5, False))
        self.assertEqual([i["pedido"] for i in busca["itens"]], ["pedido 7"])

    def test_apaga_uma_so_com_confirmacao(self):
        with connect(f"ws://127.0.0.1:{self.servidor.porta}", origin=ORIGEM,
                     open_timeout=3, close_timeout=1) as conexao:
            conexao.send(mensagens.montar("autenticar", token=self.token))
            conexao.recv(timeout=3)
            numero = self.pedir(conexao)["itens"][0]["id"]
            conexao.send(mensagens.montar("apagar_conversa", id=numero, confirmar=True))
            aviso = json.loads(conexao.recv(timeout=3))
            restante = self.pedir(conexao)["itens"]
        self.assertEqual((aviso["tipo"], aviso["id"]), ("conversa_apagada", numero))
        self.assertNotIn(numero, [i["id"] for i in restante])

    def test_ignora_pedido_sem_confirmacao(self):
        ler = mensagens.conversa_a_apagar
        for campos in ({"id": 1}, {"id": True, "confirmar": True}, {"id": "1", "confirmar": True}):
            self.assertIsNone(ler(mensagens.montar("apagar_conversa", **campos)), campos)
