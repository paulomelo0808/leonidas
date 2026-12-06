"""Skills de voz do Spotify: tocar, pausar, trocar de faixa, volume e música atual.

Pausa, retomada e troca de faixa usam primeiro o controle local (MPRIS), que é
instantâneo; a Web API fica como reserva (Spotify em outro aparelho, por exemplo).
"""
import time

from leonidas.apps.busca import buscar
from leonidas.apps.indice import obter_indice
from leonidas.apps.lancador import lancar
from leonidas.configuracao import leitor
from leonidas.integracoes.spotify import autenticacao, cliente, mpris, ouvindo
from leonidas.registry import skill

_INTERVALO_S = 2.0
_ESPERA_LOCAL_S = 1.0  # intervalo para o Spotify recém-aberto aparecer no sistema
_REINICIO_S = 3.0  # depois disso, o "anterior" do Spotify só reinicia a faixa
_ENTRE_ANTERIORES_S = 0.4
_PLAY_NORMAL = (2, 0.3)  # (tentativas, espera entre elas)
_PLAY_APOS_ABRIR = (8, 1.0)  # o app recém-aberto demora a aceitar o play
_GENERICAS = {"musica", "som", "spotify", "faixa"}
_VOLUMES_FALADOS = {"maximo": 100, "metade": 50}
_SEM_SPOTIFY = "Não há Spotify aberto em nenhum dispositivo."


def _cliente() -> cliente.SpotifyCliente:
    return cliente.SpotifyCliente(timeout=leitor.atual().valor("spotify.timeout_s"))


def _abrir_spotify() -> bool:
    app = buscar("spotify", obter_indice())
    return app is not None and lancar(app)


def _com_abertura(acao, abrir: bool):
    """Roda acao(cliente). Sem dispositivo, abre o app (se permitido) e repete."""
    spotify = _cliente()
    try:
        return acao(spotify)
    except cliente.ErroSemDispositivo:
        if not abrir or not _abrir_spotify():
            raise

    limite = time.monotonic() + leitor.atual().valor("spotify.espera_abrir_s")
    while True:
        time.sleep(_INTERVALO_S)
        try:
            return acao(spotify)
        except cliente.ErroSemDispositivo:
            if time.monotonic() >= limite:
                raise


def _rodar(acao, frase, abrir: bool = False) -> str:
    """Executa a ação e devolve a frase de sucesso, ou a mensagem do erro."""
    try:
        resultado = _com_abertura(acao, abrir)
    except autenticacao.ErroSpotify as erro:
        return str(erro)
    return frase(resultado)


def _abrir_e_esperar() -> bool:
    """Abre o Spotify e espera ele aparecer no sistema. True se apareceu."""
    if not _abrir_spotify():
        return False
    limite = time.monotonic() + leitor.atual().valor("spotify.espera_abrir_s")
    while time.monotonic() < limite:
        time.sleep(_ESPERA_LOCAL_S)
        if mpris.estado() is not None:
            return True
    return False


def _dar_play_local(tentativas: int, espera_s: float) -> bool:
    """Manda o play pelo sistema e confere se começou a tocar."""
    for _ in range(tentativas):
        if not mpris.retomar():
            return False
        time.sleep(espera_s)
        if mpris.estado() == "Playing":
            return True
    return False


def _garantir_tocando() -> None:
    if mpris.estado() != "Playing":
        _dar_play_local(*_PLAY_NORMAL)


def _frase_faixa(faixa: dict) -> str:
    artistas = ", ".join(a["name"] for a in faixa.get("artists", []))
    nome = faixa.get("name", "a música")
    return f"Tocando {nome}, de {artistas}." if artistas else f"Tocando {nome}."


@skill(
    "spotify_tocar",
    parametros=("consulta",),
    descricao="Pesquisa uma música no Spotify e toca; abre o Spotify se estiver fechado.",
    exemplo="toca Legião Urbana",
)
def spotify_tocar(consulta: str) -> str:
    consulta = consulta.strip()
    ouvindo.controle.cancelar()
    if consulta.casefold() in _GENERICAS:
        return spotify_retomar()
    return _rodar(lambda s: s.tocar_faixa(consulta), _frase_faixa, abrir=True)


def _artistas(item: dict) -> str:
    return ", ".join(a["name"] for a in item.get("artists", []))


def _frase_album(album: dict) -> str:
    nome = album.get("name", "o álbum")
    artistas = _artistas(album)
    if artistas:
        return f"Tocando o álbum {nome}, de {artistas}."
    return f"Tocando o álbum {nome}."


@skill(
    "spotify_tocar_album",
    parametros=("consulta",),
    descricao="Pesquisa um álbum no Spotify e toca; abre o Spotify se estiver fechado.",
    exemplo="toca o álbum Dois",
)
def spotify_tocar_album(consulta: str) -> str:
    ouvindo.controle.cancelar()
    return _rodar(lambda s: s.tocar_album(consulta.strip()), _frase_album, abrir=True)


@skill(
    "spotify_tocar_artista",
    parametros=("consulta",),
    descricao="Toca as músicas de um artista ou banda no Spotify; abre o Spotify se estiver fechado.",
    exemplo="toca a banda Legião Urbana",
)
def spotify_tocar_artista(consulta: str) -> str:
    ouvindo.controle.cancelar()
    return _rodar(
        lambda s: s.tocar_artista(consulta.strip()),
        lambda artista: f"Tocando {artista.get('name', 'o artista')}.",
        abrir=True,
    )


@skill(
    "spotify_retomar",
    descricao="Retoma a música no Spotify; se estiver fechado, abre e volta na última música.",
    exemplo="continua a música",
)
def spotify_retomar() -> str:
    ouvindo.controle.cancelar()

    def pela_api() -> str:
        return _rodar(lambda s: s.tocar(), lambda _: "Retomando.")

    estado = mpris.estado()
    if estado == "Playing":
        return "Já está tocando."

    recem_aberto = False
    if estado is None:  # Spotify fechado: abre e volta na última música
        recem_aberto = _abrir_e_esperar()
        if not recem_aberto:
            return pela_api()

    tentativas = _PLAY_APOS_ABRIR if recem_aberto else _PLAY_NORMAL
    if _dar_play_local(*tentativas):
        return "Retomando."
    return pela_api()


@skill(
    "spotify_pausar",
    descricao="Pausa a música do Spotify.",
    exemplo="pausa a música",
)
def spotify_pausar() -> str:
    if ouvindo.controle.cancelar():  # o Leo já pausou ao ouvir você
        return "Pausado."
    estado = mpris.estado()
    if estado == "Paused":
        return "Já está pausado."
    if estado == "Stopped":
        return "Não há nada tocando."
    if estado == "Playing" and mpris.pausar():
        return "Pausado."
    return _rodar(lambda s: s.pausar(), lambda _: "Pausado.")


@skill(
    "spotify_proxima",
    descricao="Passa para a próxima música do Spotify.",
    exemplo="próxima música",
)
def spotify_proxima() -> str:
    reativar = ouvindo.controle.cancelar()

    if mpris.estado() is not None and mpris.proxima():
        _garantir_tocando()  # com a música pausada, "próxima" também começa a tocar
        return "Próxima."

    def acao(spotify):
        spotify.proxima()
        if reativar:
            spotify.tocar()

    return _rodar(acao, lambda _: "Próxima.")


@skill(
    "spotify_anterior",
    descricao="Volta para a música anterior do Spotify.",
    exemplo="música anterior",
)
def spotify_anterior() -> str:
    reativar = ouvindo.controle.cancelar()

    if mpris.estado() is not None:
        posicao = mpris.posicao_s()
        if mpris.anterior():
            # Passados uns segundos, o Spotify só reinicia a faixa: volta de novo
            # para chegar de fato na anterior.
            if posicao is not None and posicao > _REINICIO_S:
                time.sleep(_ENTRE_ANTERIORES_S)
                mpris.anterior()
            _garantir_tocando()
            return "Anterior."

    def acao(spotify):
        spotify.anterior()
        if reativar:
            spotify.tocar()

    return _rodar(acao, lambda _: "Anterior.")


@skill(
    "spotify_volume",
    parametros=("valor",),
    descricao="Define o volume do Spotify de 0 a 100 (aceita 'máximo' e 'metade').",
    exemplo="volume em 40",
)
def spotify_volume(valor: str) -> str:
    valor = valor.strip().casefold()
    nivel = _VOLUMES_FALADOS[valor] if valor in _VOLUMES_FALADOS else int(valor)
    return _rodar(lambda s: s.definir_volume(nivel), lambda _: f"Volume em {nivel}.")


def _ajustar_volume(sentido: int) -> str:
    passo = leitor.atual().valor("spotify.volume_passo")

    def acao(spotify) -> int:
        atual = spotify.volume_atual()
        if atual is None:
            raise cliente.ErroSemDispositivo(_SEM_SPOTIFY)
        novo = max(0, min(100, atual + sentido * passo))
        spotify.definir_volume(novo)
        return novo

    return _rodar(acao, lambda novo: f"Volume em {novo}.")


@skill(
    "spotify_volume_mais",
    descricao="Aumenta o volume do Spotify.",
    exemplo="aumenta o volume",
)
def spotify_volume_mais() -> str:
    return _ajustar_volume(+1)


@skill(
    "spotify_volume_menos",
    descricao="Diminui o volume do Spotify.",
    exemplo="diminui o volume",
)
def spotify_volume_menos() -> str:
    return _ajustar_volume(-1)


@skill(
    "spotify_atual",
    descricao="Diz qual música está tocando no Spotify.",
    exemplo="que música é essa",
)
def spotify_atual() -> str:
    return _rodar(
        lambda s: s.descrever_atual(),
        lambda frase: frase or "Não há nada tocando.",
    )