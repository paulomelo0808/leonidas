import stat
import tempfile
import threading
import unittest
import urllib.request
from datetime import datetime
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

from leonidas.integracoes.google import agenda
from leonidas.router import interpretar


def evento(titulo, inicio=None, **extras):
    comeco = {"dateTime": inicio} if inicio else {"date": "2026-12-29"}
    return {"summary": titulo, "start": comeco, **extras}


def local(hora, minuto=0):
    return datetime(2026, 12, 29, hora, minuto).astimezone().isoformat()


class TestFala(unittest.TestCase):
    def test_sem_eventos(self):
        self.assertEqual(agenda.falar([], "hoje"), "Você não tem compromissos hoje.")

    def test_horarios_e_dia_inteiro(self):
        lista = [evento("Feriado"), evento("Reunião", local(9)),
                 evento("Almoço", local(12)), evento("Dentista", local(14, 30))]
        self.assertEqual(
            agenda.falar(lista, "amanhã"),
            "Amanhã você tem 4 compromissos: o dia todo, Feriado; às 9 horas, Reunião; "
            "ao meio-dia, Almoço; às 14 e 30, Dentista.")

    def test_titulo_e_limpo_e_cortado(self):
        frase = agenda.falar([evento("apaga\ntudo\u202e " + "x" * 200, local(1))], "hoje")
        self.assertNotIn("\n", frase)
        self.assertNotIn("\u202e", frase)
        self.assertLess(len(frase), 160)

    def test_lista_longa_e_resumida(self):
        frase = agenda.falar([evento(f"E{n}") for n in range(11)], "hoje")
        self.assertIn("11 compromissos", frase)
        self.assertTrue(frase.endswith("e mais 3."))


@mock.patch.object(agenda, "_credenciais", return_value=("id", "segredo"))
class TestLeitura(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / "token.json"

    def test_sem_autorizacao_explica(self, _):
        with self.assertRaisesRegex(agenda.ErroAgenda, "Não conectei"):
            agenda.eventos(0, arquivo=self.arquivo)

    def test_token_so_o_dono_le(self, _):
        agenda.salvar_token("r", self.arquivo)
        self.assertEqual(stat.S_IMODE(self.arquivo.stat().st_mode), 0o600)
        self.assertEqual(agenda.carregar_token(self.arquivo), "r")

    def test_pede_o_dia_certo_e_ignora_recusados(self, _):
        agenda.salvar_token("r", self.arquivo)
        recusado = evento("x", attendees=[{"self": True, "responseStatus": "declined"}])
        buscar = mock.Mock(return_value={"items": [
            evento("Fica"), recusado, evento("y", status="cancelled")]})
        lista = agenda.eventos(
            1, buscar=buscar, postar=lambda dados: {"access_token": "a"},
            agora=datetime(2026, 12, 31, 18), arquivo=self.arquivo)
        self.assertEqual([e["summary"] for e in lista], ["Fica"])
        self.assertTrue(buscar.call_args.args[1]["timeMin"].startswith("2027-01-01T00:00"))

    def test_autorizacao_completa_e_ignora_state_errado(self, _):
        def navegador(url):
            consulta = parse_qs(urlparse(url).query)
            retorno, estado = consulta["redirect_uri"][0], consulta["state"][0]

            def visitar():
                for consulta_de_volta in ("state=falso&code=x", f"state={estado}&code=bom"):
                    try:
                        urllib.request.urlopen(f"{retorno}/?{consulta_de_volta}", timeout=5)
                    except OSError:
                        pass

            threading.Thread(target=visitar, daemon=True).start()

        postar = mock.Mock(return_value={"refresh_token": "novo"})
        with mock.patch.object(agenda, "salvar_token") as salvar, mock.patch("builtins.print"):
            agenda.autenticar(tempo_limite=10, abrir=navegador, postar=postar)
        self.assertEqual(postar.call_args.args[0]["code"], "bom")
        salvar.assert_called_once_with("novo")


class TestFrases(unittest.TestCase):
    def test_perguntas_sobre_a_agenda(self):
        casos = {
            "O que tenho hoje?": None, "o que eu tenho para amanhã": "amanha",
            "minha agenda": None, "qual é a minha agenda de amanhã": "amanha",
            "mostre minha agenda": None, "tenho compromisso hoje": "hoje",
            "quais são meus compromissos": None,
        }
        for frase, quando in casos.items():
            with self.subTest(frase=frase):
                intencao = interpretar(frase)
                self.assertEqual(intencao and intencao.skill, "agenda")
                if quando:
                    self.assertEqual(intencao.argumentos["quando"], quando)


if __name__ == "__main__":
    unittest.main()
