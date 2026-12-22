"""Testes do fluxo completo `extrair`: leitor -> detector -> extrator."""

import pytest

from extrator_xml_fiscal import TipoDocumento, TipoNaoSuportadoError, XMLInvalidoError, extrair
from extrator_xml_fiscal.extratores import Extrator, base, registrar


@pytest.fixture
def registro_vazio(monkeypatch):
    monkeypatch.setattr(base, "_REGISTRO", {})


@pytest.fixture
def extrator_falso(registro_vazio):
    """Registra um extrator mínimo de NF-e/NFC-e que devolve os itens."""

    @registrar
    class ExtratorFalso(Extrator):
        tipos = (TipoDocumento.NFE, TipoDocumento.NFCE)
        force_list = ("det",)

        def extrair(self, dados):
            nfe = dados["nfeProc"]["NFe"]["infNFe"]
            return {"itens": [det["prod"]["xProd"] for det in nfe["det"]]}

    return ExtratorFalso


def test_extrair_adiciona_tipo_e_dados_do_extrator(fixture_xml, extrator_falso):
    resultado = extrair(fixture_xml("nfe/nfe_autorizada.xml"))
    assert resultado == {
        "tipo": TipoDocumento.NFE,
        "itens": ["PARAFUSO SEXTAVADO 10MM (CAIXA)", "CHAVE DE FENDA PHILLIPS"],
    }


def test_extrair_aplica_force_list_do_extrator(fixture_xml, extrator_falso):
    # A NFC-e tem um único <det>: sem force_list ele viria como dict, não lista.
    resultado = extrair(fixture_xml("nfe/nfce_autorizada.xml"))
    assert resultado == {"tipo": TipoDocumento.NFCE, "itens": ["CAFE ESPRESSO"]}


def test_extrair_aceita_bytes_e_texto(fixture_xml, extrator_falso):
    caminho = fixture_xml("nfe/nfce_autorizada.xml")
    esperado = extrair(caminho)
    assert extrair(caminho.read_bytes()) == esperado
    assert extrair(caminho.read_text(encoding="utf-8")) == esperado


def test_extrair_tipo_sem_extrator(fixture_xml, registro_vazio):
    with pytest.raises(TipoNaoSuportadoError, match="CTe"):
        extrair(fixture_xml("cte/cte_autorizado.xml"))


def test_extrair_xml_invalido():
    with pytest.raises(XMLInvalidoError):
        extrair(b"<nfeProc>")
