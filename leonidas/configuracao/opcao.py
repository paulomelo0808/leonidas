"""Uma configuração declarada: chave, padrão, limites, passo, descrição e se vale por voz."""
from dataclasses import dataclass

GRUPOS_SO_MANUAIS = ("seguranca",)  # nunca podem ser mudados por voz


@dataclass(frozen=True)
class Opcao:
    chave: str  # "grupo.nome", por exemplo "fala.velocidade"
    padrao: int | float
    minimo: int | float
    maximo: int | float
    passo: int | float
    descricao: str
    por_voz: bool = False

    def __post_init__(self):
        grupo, _, nome = self.chave.partition(".")
        if not grupo or not nome or "." in nome:
            raise ValueError(f"chave inválida {self.chave!r}: use grupo.nome")
        if not self.descricao.strip():
            raise ValueError(f"{self.chave}: falta a descrição")
        if self.passo <= 0:
            raise ValueError(f"{self.chave}: o passo precisa ser positivo")
        if not self.minimo <= self.padrao <= self.maximo:
            raise ValueError(f"{self.chave}: o padrão está fora de mínimo e máximo")
        if self.por_voz and grupo in GRUPOS_SO_MANUAIS:
            raise ValueError(f"{self.chave}: configuração de segurança não muda por voz")

    @property
    def grupo(self) -> str:
        return self.chave.partition(".")[0]