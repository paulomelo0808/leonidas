"""O que a aba Configurações pode ver e mudar. Só o que está aqui.

Porta, token, endereços permitidos e a lista de comandos do site ficam de fora:
um problema na página não pode abrir a porta para o resto.
"""
import json
import logging
import urllib.parse
import urllib.request

from leonidas import perguntas
from leonidas.configuracao import ajuste, leitor
from leonidas.configuracao.registro import obter
from leonidas.integracoes.google import agenda
from leonidas.integracoes.spotify import armazenamento
from leonidas.interface import painel

log = logging.getLogger(__name__)

# chave: (grupo na tela, nome, explicação, mínimo aceito pelo site ou None)
EDITAVEIS = {
    "fala.velocidade": ("Voz", "Velocidade da fala", "Maior é mais devagar.", None),
    "voz.wake_limiar": ("Escuta", "Rigor do “Ei Léo”",
                        "Maior evita ativar sem querer; menor ouve mais fácil.", None),
    "voz.limiar_minimo": ("Escuta", "Volume mínimo do microfone",
                          "Aumente se o ruído for tomado por fala. Vale após reiniciar o Leo.", None),
    "voz.silencio_para_parar_s": ("Escuta", "Silêncio que encerra a frase (s)",
                                  "Aumente se ele cortar você no meio.", None),
    "voz.espera_comando_s": ("Escuta", "Espera pelo comando (s)",
                             "Tempo para começar a falar.", None),
    "conversa.perguntar": ("Perguntas livres", "Perguntar antes de pensar (1 sim, 0 não)",
                           "Com 0, vai direto ao Ollama.", None),
    "conversa.timeout_s": ("Perguntas livres", "Espera máxima pelo Ollama (s)", "", None),
    # Zero apagaria tudo: isso só pelo botão, que pede confirmação.
    "seguranca.retencao_dias": ("Privacidade", "Dias de histórico guardado",
                                "Diminuir apaga o que for mais antigo.", 1),
}
GEOCODIFICAR = "https://geocoding-api.open-meteo.com/v1/search?"


def _json(url: str) -> dict:
    abridor = urllib.request.build_opener()
    with abridor.open(url, timeout=5) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def _modelos() -> list[str]:
    try:
        dados = _json(perguntas.URL.replace("/api/chat", "/api/tags"))
        return sorted(str(m["name"]) for m in dados["models"])
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _item(chave: str, atual) -> dict:
    grupo, nome, ajuda, minimo = EDITAVEIS[chave]
    o = obter(chave)
    return {"chave": chave, "grupo": grupo, "nome": nome, "ajuda": ajuda,
            "valor": atual.valor(chave), "padrao": o.padrao, "passo": o.passo,
            "minimo": o.minimo if minimo is None else minimo, "maximo": o.maximo}


def ler() -> dict:
    atual = leitor.atual()
    modelos = _modelos()
    return {
        "itens": [_item(chave, atual) for chave in EDITAVEIS],
        "modelo": perguntas.modelo(), "modelos": modelos,
        "cidade": perguntas.ler_ajuste("cidade") or "Montes Claros",
        "conexoes": {
            "Ollama": bool(modelos),
            "Agenda do Google": agenda.ARQUIVO_TOKEN.is_file(),
            "Spotify do Leo": armazenamento.ARQUIVO_TOKENS.is_file(),
        },
    }


def ajustar(chave, valor) -> str:
    """valor None volta ao padrão. Devolve a frase para mostrar."""
    if chave not in EDITAVEIS:
        return "Essa configuração não muda pelo site."
    grupo, _, nome = chave.partition(".")
    pasta = leitor._pasta_ajustes()
    try:
        if valor is None:
            ajuste._remover(pasta, grupo, nome)
        else:
            valor = leitor._validar(obter(chave), valor)
            minimo = EDITAVEIS[chave][3]
            if minimo is not None and valor < minimo:
                raise ValueError("abaixo do mínimo do site")
            ajuste._gravar(pasta, grupo, nome, valor)
    except (OSError, TypeError, ValueError):
        log.warning("Interface: não gravei %s", chave, exc_info=True)
        return "Valor não aceito."
    leitor.recarregar()
    return "Salvo."


def escolher_modelo(nome) -> str:
    if nome not in _modelos():
        return "Esse modelo não está instalado."
    perguntas.gravar_ajuste("modelo", nome)
    return "Salvo."


def escolher_cidade(nome) -> str:
    if not isinstance(nome, str) or not 2 <= len(nome.strip()) <= 60:
        return "Digite o nome da cidade."
    consulta = urllib.parse.urlencode({"name": nome.strip(), "count": 1, "language": "pt"})
    try:
        achado = _json(GEOCODIFICAR + consulta)["results"][0]
        latitude, longitude = float(achado["latitude"]), float(achado["longitude"])
        titulo = f'{achado["name"]}, {achado.get("admin1") or achado.get("country", "")}'
        pasta = leitor._pasta_ajustes()
        ajuste._gravar(pasta, "clima", "latitude", round(latitude, 4))
        ajuste._gravar(pasta, "clima", "longitude", round(longitude, 4))
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return "Não achei essa cidade."
    perguntas.gravar_ajuste("cidade", titulo)
    painel._guardado.update(ate=0.0, valor=None)  # o clima da tela muda já
    leitor.recarregar()
    return f"Cidade: {titulo}."
