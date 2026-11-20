"""As configurações do Leonidas. Para criar uma nova, declare aqui."""
from leonidas.configuracao.opcao import Opcao
from leonidas.configuracao.registro import registrar

registrar(Opcao(
    chave="fala.velocidade", padrao=1.08, minimo=0.8, maximo=1.5, passo=0.05,
    descricao="Velocidade da fala (length_scale do Piper): maior é mais lento, menor é mais rápido.",
    por_voz=True,
    nome_falado="velocidade da fala",
    rotulos_voz=("mais rápido", "mais devagar"),
))
registrar(Opcao(
    chave="voz.silencio_para_parar_s", padrao=0.9, minimo=0.4, maximo=2.0, passo=0.1,
    descricao="Segundos de silêncio que encerram a gravação de um comando.",
))
registrar(Opcao(
    chave="voz.limiar_minimo", padrao=300, minimo=100, maximo=1500, passo=50,
    descricao="Piso do limiar de volume que separa fala de ruído, mesmo em ambiente muito silencioso.",
))
registrar(Opcao(
    chave="voz.wake_limiar", padrao=0.70, minimo=0.30, maximo=0.95, passo=0.05,
    descricao="Confiança mínima do openWakeWord para aceitar o 'Ei Léo'.",
))
registrar(Opcao(
    chave="seguranca.retencao_dias", padrao=90, minimo=0, maximo=3650, passo=1,
    descricao="Dias que o histórico de comandos fica guardado no banco; 0 desliga o histórico e apaga o que existir.",
))