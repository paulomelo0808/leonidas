import unittest

from leonidas import configuracao
from leonidas.configuracao import Opcao, obter, por_voz, todas


class TestRegistro(unittest.TestCase):
    def test_ha_configuracoes_registradas(self):
        self.assertGreaterEqual(len(todas()), 4)

    def test_toda_configuracao_tem_descricao(self):
        for opcao in todas():
            with self.subTest(chave=opcao.chave):
                self.assertGreaterEqual(len(opcao.descricao.strip()), 10)

    def test_padrao_dentro_dos_limites(self):
        for opcao in todas():
            with self.subTest(chave=opcao.chave):
                self.assertLessEqual(opcao.minimo, opcao.padrao)
                self.assertLessEqual(opcao.padrao, opcao.maximo)
                self.assertGreater(opcao.passo, 0)

    def test_seguranca_nunca_muda_por_voz(self):
        for opcao in todas():
            if opcao.grupo == "seguranca":
                self.assertFalse(opcao.por_voz)

    def test_so_a_velocidade_muda_por_voz_por_enquanto(self):
        self.assertEqual([o.chave for o in por_voz()], ["fala.velocidade"])

    def test_obter_chave_desconhecida_falha(self):
        with self.assertRaises(KeyError):
            obter("fala.nao_existe")


class TestOpcao(unittest.TestCase):
    def _opcao(self, **extra):
        base = dict(chave="x.y", padrao=1, minimo=0, maximo=2, passo=1, descricao="Descrição de teste.")
        return Opcao(**{**base, **extra})

    def test_recusa_descricao_vazia(self):
        with self.assertRaises(ValueError):
            self._opcao(descricao="  ")

    def test_recusa_padrao_fora_dos_limites(self):
        with self.assertRaises(ValueError):
            self._opcao(padrao=5)

    def test_recusa_chave_sem_grupo(self):
        with self.assertRaises(ValueError):
            self._opcao(chave="velocidade")

    def test_recusa_passo_nao_positivo(self):
        with self.assertRaises(ValueError):
            self._opcao(passo=0)

    def test_recusa_seguranca_por_voz(self):
        with self.assertRaises(ValueError):
            self._opcao(chave="seguranca.confirmar_fechar", por_voz=True)