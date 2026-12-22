from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from extrator_xml_fiscal.conversores import (
    data,
    decimal,
    para_data,
    para_data_hora,
    para_decimal,
    para_inteiro,
)
from extrator_xml_fiscal.erros import ValorInvalidoError
from extrator_xml_fiscal.serializacao import para_json
from extrator_xml_fiscal.utilitarios import mapear


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("500.00", Decimal("500.00")), (" 0.1000 ", Decimal("0.1000")), ("12", Decimal("12"))],
)
def test_para_decimal(texto, esperado):
    resultado = para_decimal(texto)
    assert resultado == esperado
    assert str(resultado) == str(esperado)  # preserva as casas decimais


@pytest.mark.parametrize("texto", ["1,50", "abc", "", "NaN", "Infinity"])
def test_para_decimal_invalido(texto):
    with pytest.raises(ValorInvalidoError, match="Número inválido"):
        para_decimal(texto)


def test_para_inteiro():
    assert para_inteiro(" 8000 ") == 8000


@pytest.mark.parametrize("texto", ["8000.00", "abc", ""])
def test_para_inteiro_invalido(texto):
    with pytest.raises(ValorInvalidoError, match="Número inteiro inválido"):
        para_inteiro(texto)


def test_para_data_hora_com_fuso():
    assert para_data_hora("2026-12-01T10:00:00-03:00") == datetime(2026, 12, 1, 13, 0, tzinfo=UTC)


def test_para_data():
    assert para_data("2026-12-31") == date(2026, 12, 31)


@pytest.mark.parametrize("conversor", [para_decimal, para_inteiro, para_data_hora, para_data])
def test_conversores_aceitam_none(conversor):
    assert conversor(None) is None


@pytest.mark.parametrize(
    ("conversor", "texto"), [(para_data_hora, "01/12/2026 10:00"), (para_data, "31/12/2026")]
)
def test_datas_invalidas(conversor, texto):
    with pytest.raises(ValorInvalidoError):
        conversor(texto)


def test_mapear_com_campos_convertidos():
    origem = {"vNF": "10.50", "dVenc": "2026-12-31", "nNF": "007"}
    campos = {"valor": decimal("vNF"), "vencimento": data("dVenc"), "numero": "nNF"}
    assert mapear(origem, campos) == {
        "valor": Decimal("10.50"),
        "vencimento": date(2026, 12, 31),
        "numero": "007",
    }


def test_mapear_campo_convertido_ausente():
    assert mapear({}, {"valor": decimal("vNF")}) == {"valor": None}
    assert mapear({}, {"valor": decimal("vNF")}, omitir_ausentes=True) == {}


def test_mapear_erro_indica_a_tag():
    with pytest.raises(ValorInvalidoError, match=r"<vNF>: Número inválido: '1,50'"):
        mapear({"vNF": "1,50"}, {"valor": decimal("vNF")})


def test_para_json_tipos():
    dados = {
        "valor": Decimal("0.10"),
        "emissao": datetime(2026, 12, 1, 10, 0, tzinfo=timezone(timedelta(hours=-3))),
        "vencimento": date(2026, 12, 31),
        "nome": "AÇÃO",
    }
    assert para_json(dados) == (
        '{"valor": "0.10", "emissao": "2026-12-01T10:00:00-03:00", '
        '"vencimento": "2026-12-31", "nome": "AÇÃO"}'
    )


def test_para_json_tipo_desconhecido():
    with pytest.raises(TypeError):
        para_json({"x": object()})
