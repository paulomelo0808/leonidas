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
registrar(Opcao(
    chave="voz.espera_comando_s", padrao=8.0, minimo=2.0, maximo=30.0, passo=1.0,
    descricao="Segundos que o Leo espera você começar a falar um comando antes de voltar a dormir.",
))
registrar(Opcao(
    chave="voz.guarda_s", padrao=0.2, minimo=0.0, maximo=1.5, passo=0.1,
    descricao="Segundos de áudio descartados depois da fala do Leo, para ele não ouvir a própria voz.",
))
registrar(Opcao(
    chave="voz.guardar_audios_dias", padrao=3, minimo=0, maximo=30, passo=1,
    descricao="Dias que o áudio de cada comando fica guardado neste computador para conferir a transcrição (0 desliga).",
))
registrar(Opcao(
    chave="sessao.validade_caderno_s", padrao=1800, minimo=60, maximo=86400, passo=60,
    descricao="Segundos que o último projeto citado numa anotação continua valendo.",
))
registrar(Opcao(
    chave="sessao.tempo_navegacao_s", padrao=600, minimo=30, maximo=86400, passo=30,
    descricao="Segundos até o Leo esquecer a pasta em que você está navegando.",
))
registrar(Opcao(
    chave="clima.latitude", padrao=-16.73, minimo=-90.0, maximo=90.0, passo=0.01,
    descricao="Latitude do local da previsão do tempo (padrão: Montes Claros, MG).",
))
registrar(Opcao(
    chave="clima.longitude", padrao=-43.86, minimo=-180.0, maximo=180.0, passo=0.01,
    descricao="Longitude do local da previsão do tempo (padrão: Montes Claros, MG).",
))
registrar(Opcao(
    chave="clima.timeout_s", padrao=8, minimo=2, maximo=30, passo=1,
    descricao="Segundos que o Leo espera o Open-Meteo responder antes de desistir.",
))
registrar(Opcao(
    chave="spotify.timeout_s", padrao=8, minimo=2, maximo=30, passo=1,
    descricao="Segundos que o Leo espera o Spotify responder antes de desistir.",
))
registrar(Opcao(
    chave="spotify.volume_passo", padrao=10, minimo=5, maximo=50, passo=5,
    descricao="Quanto o volume do Spotify sobe ou desce em 'aumenta/diminui o volume'.",
))
registrar(Opcao(
    chave="spotify.espera_abrir_s", padrao=15, minimo=5, maximo=60, passo=5,
    descricao="Segundos que o Leo espera o Spotify abrir antes de repetir o comando.",
))
registrar(Opcao(
    chave="spotify.pausar_ao_ouvir", padrao=1, minimo=0, maximo=1, passo=1,
    descricao="1 pausa a música quando você diz 'Ei Léo' e retoma depois; 0 desliga.",
))
registrar(Opcao(
    chave="interface.porta", padrao=8765, minimo=1024, maximo=65535, passo=1,
    descricao="Porta em 127.0.0.1 onde a interface acompanha o Leo.",
))

registrar(Opcao(
    chave="conversa.timeout_s", padrao=90, minimo=5, maximo=300, passo=5,
    descricao="Segundos esperando o Ollama responder uma pergunta livre.",
))

registrar(Opcao(
    chave="conversa.perguntar", padrao=1, minimo=0, maximo=1, passo=1,
    descricao="1 pergunta antes de consultar o Ollama; 0 consulta direto.",
))
