"""Frases de voz do Spotify.

As frases chegam normalizadas (minúsculas, sem acentos nem pontuação). A ordem
importa: a primeira regra que casar vence, então os casos específicos vêm antes
do "toca <música>", que aceita qualquer texto.
"""

_ALVO = r"(?: (?:a|o))?(?: (?:musica|som|spotify))?"
_DO_SPOTIFY = r"(?: (?:do spotify|da musica))?"


def regras() -> list[tuple[str, str]]:
    return [
        # Próxima faixa
        (
            r"^(?:(?:toca|toque|pula|pule|pular|passa|passe|passar|avanca|avance)"
            r"(?: (?:para|pra))? )?(?:a |o )?(?:proxima|proximo)(?: (?:musica|faixa|som))?$",
            "spotify_proxima",
        ),
        (
            r"^(?:pula|pule|pular|passa|passe|passar) (?:a |essa |esta )?(?:musica|faixa)$",
            "spotify_proxima",
        ),
        # Faixa anterior
        (
            r"^(?:(?:toca|toque|volta|volte|voltar)(?: (?:para|pra))? )?(?:a )?"
            r"(?:(?:musica|faixa) )?anterior$",
            "spotify_anterior",
        ),
        # Pausar (para/pare exigem dizer o que parar: "pare" sozinho encerra o Leo)
        (
            r"^(?:(?:pausa|pause|pausar)(?: (?:a |o )?(?:musica|som|spotify))?"
            r"|(?:para|pare|parar) (?:a |o )?(?:musica|som|spotify))$",
            "spotify_pausar",
        ),
        # Retomar (antes do "toca <música>", senão "toca a música" viraria busca)
        (
            r"^(?:(?:toca|toque|tocar|continua|continue|continuar|retoma|retome|retomar"
            r"|da play|de play|play)" + _ALVO + r"(?: de novo)?"
            r"|volta a tocar|volte a tocar)$",
            "spotify_retomar",
        ),
        # Volume
        (
            r"^(?:volume|(?:poe|ponha|coloca|coloque|bota|bote|muda|mude|ajusta|ajuste|deixa|deixe)"
            r" (?:o )?volume)" + _DO_SPOTIFY
            + r"(?: (?:em|para|pra|a|no))? (?P<valor>\d{1,3}|maximo|metade)(?: por cento)?$",
            "spotify_volume",
        ),
        (
            r"^(?:(?:aumenta|aumente|aumentar|sobe|suba|subir) (?:o )?volume"
            r"|(?:poe|ponha|deixa|deixe) (?:o )?volume mais alto)" + _DO_SPOTIFY + r"$",
            "spotify_volume_mais",
        ),
        (
            r"^(?:(?:diminui|diminua|diminuir|abaixa|abaixe|abaixar|baixa|baixe|baixar) (?:o )?volume"
            r"|(?:poe|ponha|deixa|deixe) (?:o )?volume mais baixo)" + _DO_SPOTIFY + r"$",
            "spotify_volume_menos",
        ),
        # Música atual
        (
            r"^(?:(?:que|qual) (?:musica|som) (?:e|eh) (?:essa|esta|esse)"
            r"|(?:que|qual) (?:musica|som) (?:esta|ta) tocando"
            r"|o que (?:esta|ta) tocando"
            r"|qual (?:e )?a musica atual)$",
            "spotify_atual",
        ),
        # Álbum e artista (antes do "toca <música>", que aceita qualquer texto)
        (
            r"^(?:toca|toque|tocar|bota|bote|poe|ponha|reproduz|reproduza)"
            r"(?: (?:o|um))? (?:album|disco) (?P<consulta>.+?)(?: no spotify)?$",
            "spotify_tocar_album",
        ),
        (
            r"^(?:toca|toque|tocar|bota|bote|poe|ponha|reproduz|reproduza)"
            r"(?: (?:o|a|um|uma))? (?:artista|banda|cantor|cantora|grupo)"
            r" (?P<consulta>.+?)(?: no spotify)?$",
            "spotify_tocar_artista",
        ),
        (
            r"^(?:toca|toque|tocar|bota|bote|poe|ponha)(?: (?:as|umas))? musicas"
            r" (?:de|do|da|dos|das) (?P<consulta>.+?)(?: no spotify)?$",
            "spotify_tocar_artista",
        ),
        # Tocar uma música (por último: aceita qualquer texto depois do verbo)
        (
            r"^(?:toca|toque|tocar|reproduz|reproduza|bota|bote|poe|ponha)"
            r"(?: (?:a|o|as|os|uma|um))?(?: (?:musica|faixa|cancao))?"
            r"(?: (?:de|do|da|dos|das))? (?P<consulta>.+?)(?: no spotify)?$",
            "spotify_tocar",
        ),
    ]