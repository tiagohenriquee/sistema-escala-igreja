"""Ministérios atendidos pelo sistema.

Cada ministério é um espaço isolado: integrantes, funções, dias e escalas de um
não aparecem para o outro. O slug é o que viaja no token JWT e nas colunas
``ministry`` das tabelas.
"""

from __future__ import annotations

from dataclasses import dataclass

MIDIA = "midia"
LOUVOR = "louvor"

DEFAULT_MINISTRY = MIDIA


@dataclass(frozen=True)
class Ministry:
    slug: str
    label: str
    team_label: str


MINISTRIES: dict[str, Ministry] = {
    MIDIA: Ministry(slug=MIDIA, label="Mídia", team_label="Equipe de Mídia"),
    LOUVOR: Ministry(slug=LOUVOR, label="Louvor", team_label="Equipe de Louvor"),
}


def get_ministry(slug: str) -> Ministry:
    return MINISTRIES.get(slug, MINISTRIES[DEFAULT_MINISTRY])
