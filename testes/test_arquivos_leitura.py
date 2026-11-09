import os
import tempfile
import unittest
from pathlib import Path

from leonidas.arquivos import leitura


class _Base(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fora = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def escrever(self, rel, conteudo="oi", dados=None):
        caminho = self.home / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        if dados is None:
            caminho.write_text(conteudo, encoding="utf-8")
        else:
            caminho.write_bytes(dados)
        return caminho

    def ler(self, nome, pasta=""):
        return leitura.texto(nome, pasta, home=self.home)


class LocalizarTest(_Base):
    def test_acha_pelo_nome_falado(self):
        self.escrever("projeto/README.md", "# Titulo")
        saida = self.ler("README")
        self.assertIn("# Titulo", saida)
        self.assertIn("README.md", saida)

    def test_nome_repetido_pede_a_pasta(self):
        self.escrever("leonidas/README.md", "do leonidas")
        self.escrever("outro/README.md", "do outro")
        self.assertIn("Achei 2 arquivos", self.ler("README"))
        self.assertIn("do leonidas", self.ler("README", "leonidas"))

    def test_pasta_repetida_usa_a_mais_perto_da_home(self):
        self.escrever("leonidas/README.md", "topo")
        self.escrever("leonidas/leonidas/__init__.py", "pacote")
        self.assertIn("topo", self.ler("README", "leonidas"))

    def test_caminho_completo_home_e_relativo(self):
        arquivo = self.escrever("proj/notas.txt", "minhas notas")
        for nome in (str(arquivo), "~/proj/notas.txt", "proj/notas.txt"):
            with self.subTest(nome=nome):
                self.assertIn("minhas notas", self.ler(nome))

    def test_nao_achou(self):
        self.assertIn("Não achei o arquivo xyz", self.ler("xyz"))
        self.assertIn("Não achei a pasta abc", self.ler("README", "abc"))
        self.escrever("proj/a.txt")
        self.assertIn("Não achei", self.ler("proj/b.txt"))

    def test_nome_vazio(self):
        self.assertIn("Diga o nome", self.ler("  "))


class TravasTest(_Base):
    def test_fora_da_home(self):
        externo = self.fora / "x.txt"
        externo.write_text("segredo de fora")
        for nome in (str(externo), os.path.relpath(externo, self.home)):
            with self.subTest(nome=nome):
                saida = self.ler(nome)
                self.assertIn("dentro da pasta pessoal", saida)
                self.assertNotIn("segredo de fora", saida)

    def test_symlink_para_fora(self):
        externo = self.fora / "x.txt"
        externo.write_text("segredo de fora")
        atalho = self.home / "atalho.txt"
        atalho.symlink_to(externo)
        saida = self.ler(str(atalho))
        self.assertIn("dentro da pasta pessoal", saida)
        self.assertNotIn("segredo de fora", saida)

    def test_ocultos(self):
        for rel in (".ssh/config", ".hermes/profiles/leo/config.yaml",
                    "projeto/.env", "projeto/.git/config"):
            caminho = self.escrever(rel, "conteudo oculto")
            with self.subTest(rel=rel):
                saida = self.ler(str(caminho))
                self.assertIn("ocultos", saida)
                self.assertNotIn("conteudo oculto", saida)
        self.assertIn("ocultos", self.ler("projeto/../.ssh/config"))
        self.assertIn("ocultos", self.ler("~/.ssh/config"))

    def test_symlink_para_oculto_dentro_da_home(self):
        self.escrever(".ssh/config", "conteudo oculto")
        atalho = self.home / "atalho.txt"
        atalho.symlink_to(self.home / ".ssh" / "config")
        self.assertIn("ocultos", self.ler(str(atalho)))

    def test_nomes_de_segredo(self):
        nomes = ["senha.txt", "minha_senha.md", "meu token.txt", "access_token.json",
                 "credentials.json", "chave.pem", "id_rsa", "prod.env",
                 "api-key.txt", "segredo.txt", "Senhas.txt"]
        for nome in nomes:
            caminho = self.escrever(f"docs/{nome}", "conteudo secreto")
            with self.subTest(nome=nome):
                saida = self.ler(str(caminho))
                self.assertIn("segredos", saida)
                self.assertNotIn("conteudo secreto", saida)

    def test_nomes_parecidos_mas_inocentes_sao_lidos(self):
        for nome in ("tokenizer.py", "secretaria.txt", "chaves-de-acesso.md"):
            caminho = self.escrever(f"docs/{nome}", "ok livre")
            with self.subTest(nome=nome):
                self.assertFalse(leitura.nome_secreto(nome))
                self.assertIn("ok livre", self.ler(str(caminho)))

    def test_so_texto(self):
        binario = self.escrever("b.bin", dados=b"\x00\x01\x02")
        invalido = self.escrever("i.txt", dados=b"\xff\xfe\xfa\xfb")
        for caminho in (binario, invalido):
            with self.subTest(caminho=caminho.name):
                self.assertIn("não parece um arquivo de texto", self.ler(str(caminho)))

    def test_pasta_nao_e_arquivo(self):
        (self.home / "projeto").mkdir()
        self.assertIn("não é um arquivo", self.ler(str(self.home / "projeto")))


class TamanhoTest(_Base):
    def test_acima_de_64kb_e_recusado(self):
        grande = self.escrever("g.txt", dados=b"a" * (64 * 1024 + 1))
        self.assertIn("grande demais", self.ler(str(grande)))

    def test_exatamente_64kb_e_lido_e_cortado(self):
        limite = self.escrever("l.txt", dados=b"a" * (64 * 1024))
        saida = self.ler(str(limite))
        self.assertIn("cortado", saida)

    def test_resposta_cortada_em_4000_caracteres_com_aviso(self):
        longo = self.escrever("longo.txt", "a" * 5000)
        saida = self.ler(str(longo))
        self.assertIn("mostrei 4000 de 5000 caracteres", saida)
        self.assertLess(len(saida), 4200)

    def test_arquivo_curto_vai_inteiro_e_vazio_avisa(self):
        curto = self.escrever("c.txt", "linha 1\nlinha 2")
        saida = self.ler(str(curto))
        self.assertIn("linha 2", saida)
        self.assertNotIn("cortado", saida)
        vazio = self.escrever("v.txt", "  \n")
        self.assertIn("está vazio", self.ler(str(vazio)))