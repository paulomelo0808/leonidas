import pytest

import leonidas.skills  # noqa: F401
from leonidas.registry import todas
from leonidas.router import interpretar

SKILLS = [s for s in todas() if not s.nome.startswith("_")]


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.nome)
def test_skill_tem_descricao_e_exemplo(skill):
    assert skill.descricao.strip(), f"{skill.nome} sem descricao"
    assert skill.exemplo.strip(), f"{skill.nome} sem exemplo"


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.nome)
def test_exemplo_cai_na_propria_skill(skill):
    intencao = interpretar(skill.exemplo)
    assert intencao is not None, f"{skill.nome}: {skill.exemplo!r} não casou com nenhuma regra"
    assert intencao.skill == skill.nome, (
        f"{skill.nome}: {skill.exemplo!r} caiu em {intencao.skill}"
    )
