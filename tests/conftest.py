from pathlib import Path

import pytest

PASTA_FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_xml():
    """Devolve o caminho de uma fixture, ex.: `fixture_xml("nfe/nfe_autorizada.xml")`."""

    def _caminho(nome: str) -> Path:
        caminho = PASTA_FIXTURES / nome
        if not caminho.is_file():
            raise FileNotFoundError(f"Fixture não encontrada: {caminho}")
        return caminho

    return _caminho
