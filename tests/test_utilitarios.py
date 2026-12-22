import pytest

from extrator_xml_fiscal.utilitarios import pegar

DADOS = {
    "ide": {"nNF": "1", "vazio": None},
    "det": [{"@nItem": "1"}, {"@nItem": "2"}],
}


@pytest.mark.parametrize(
    ("caminho", "esperado"),
    [
        (("ide", "nNF"), "1"),
        (("det", 1, "@nItem"), "2"),
        (("det", -1, "@nItem"), "2"),
        (("ide",), {"nNF": "1", "vazio": None}),
        ((), DADOS),
    ],
)
def test_pegar_caminhos_existentes(caminho, esperado):
    assert pegar(DADOS, *caminho) == esperado


@pytest.mark.parametrize(
    "caminho",
    [
        ("ide", "serie"),  # chave ausente
        ("det", 5, "@nItem"),  # índice fora da lista
        ("ide", 0),  # índice em dicionário
        ("det", "nItem"),  # chave em lista
        ("ide", "nNF", "x"),  # descer em texto
        ("ide", "vazio"),  # tag vazia (<vazio/>) vira None no xmltodict
    ],
)
def test_pegar_devolve_padrao_quando_falta(caminho):
    assert pegar(DADOS, *caminho) is None
    assert pegar(DADOS, *caminho, padrao="X") == "X"
