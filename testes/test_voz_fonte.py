import unittest

from leonidas.voz.fonte import SemPipeWire, aguardar_fonte, escolher_fonte

ANALOGICA = "alsa_input.pci-0000_0b_00.4.analog-stereo"
WEBCAM = "alsa_input.usb-Web_Camera_Web_Camera_240729163401-02.mono-fallback"


def no(id_, nome, classe="Audio/Source", prioridade=2000):
    return {
        "id": id_,
        "type": "PipeWire:Interface:Node",
        "info": {"props": {"media.class": classe, "node.name": nome, "priority.session": prioridade}},
    }


def relogio_falso():
    estado = {"t": 0.0}

    def dormir(segundos):
        estado["t"] += segundos

    return (lambda: estado["t"]), dormir


class TestEscolherFonte(unittest.TestCase):
    def test_escolhe_a_analogica_e_ignora_a_webcam(self):
        objetos = [no(45, WEBCAM), no(61, ANALOGICA, prioridade=2009)]
        self.assertEqual(escolher_fonte(objetos), (61, ANALOGICA))

    def test_prioridade_em_texto_nao_quebra(self):
        self.assertEqual(escolher_fonte([no(61, ANALOGICA, prioridade="2009")]), (61, ANALOGICA))

    def test_ignora_saidas_e_objetos_que_nao_sao_no(self):
        objetos = [
            no(48, "alsa_output.pci-0000_0b_00.4.analog-stereo", classe="Audio/Sink"),
            {"id": 1, "type": "PipeWire:Interface:Device"},
        ]
        self.assertIsNone(escolher_fonte(objetos))

    def test_preferencia_configuravel(self):
        objetos = [no(45, WEBCAM), no(61, ANALOGICA)]
        self.assertEqual(escolher_fonte(objetos, "usb"), (45, WEBCAM))


class TestAguardarFonte(unittest.TestCase):
    def test_define_o_padrao_sem_reiniciar(self):
        relogio, dormir = relogio_falso()
        definidos = []
        nome = aguardar_fonte(
            "analog",
            listar=lambda: [no(61, ANALOGICA)],
            reiniciar=lambda: self.fail("não devia reiniciar"),
            definir=definidos.append,
            dormir=dormir,
            relogio=relogio,
        )
        self.assertEqual((nome, definidos), (ANALOGICA, [61]))

    def test_reinicia_o_wireplumber_quando_nao_ha_entrada(self):
        relogio, dormir = relogio_falso()
        reinicios, definidos = [], []
        nome = aguardar_fonte(
            "analog",
            listar=lambda: [no(61, ANALOGICA)] if reinicios else [],
            reiniciar=lambda: reinicios.append(1),
            definir=definidos.append,
            dormir=dormir,
            relogio=relogio,
        )
        self.assertEqual((nome, reinicios, definidos), (ANALOGICA, [1], [61]))

    def test_espera_sem_reiniciar_de_novo(self):
        relogio, dormir = relogio_falso()
        chamadas, reinicios = [], []

        def listar():
            chamadas.append(1)
            return [no(61, ANALOGICA)] if len(chamadas) > 40 else []

        nome = aguardar_fonte(
            "analog",
            listar=listar,
            reiniciar=lambda: reinicios.append(1),
            definir=lambda _id: None,
            dormir=dormir,
            relogio=relogio,
        )
        self.assertEqual((nome, reinicios), (ANALOGICA, [1]))

    def test_sem_pw_dump_usa_a_fonte_padrao(self):
        def listar():
            raise SemPipeWire

        self.assertIsNone(aguardar_fonte("analog", listar=listar))