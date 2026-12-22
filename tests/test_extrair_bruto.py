import pytest

from extrator_xml_fiscal import (
    TipoDocumento,
    TipoNaoSuportadoError,
    XMLInvalidoError,
    extrair_bruto,
    extrair_json,
)
from extrator_xml_fiscal.extratores import base


def test_nfe_completa_sem_normalizar(fixture_xml):
    resultado = extrair_bruto(fixture_xml("nfe/nfe_autorizada.xml"))
    assert resultado["tipo"] is TipoDocumento.NFE
    nfe = resultado["dados"]["nfeProc"]
    assert nfe["@versao"] == "4.00"
    assert "@xmlns" not in nfe
    assert nfe["NFe"]["infNFe"]["ide"]["nNF"] == "1234"  # nomes e textos do XML
    assert "Signature" in nfe["NFe"]  # nada é descartado


def test_usa_force_list_do_extrator(fixture_xml):
    # A NFC-e tem um único <det>; como na extração normal, vem como lista.
    resultado = extrair_bruto(fixture_xml("nfe/nfce_autorizada.xml"))
    det = resultado["dados"]["nfeProc"]["NFe"]["infNFe"]["det"]
    assert isinstance(det, list)
    assert len(det) == 1


def test_documento_desconhecido_nao_e_erro():
    xml = """<ns2:CompNfse xmlns:ns2="http://www.abrasf.org.br/nfse.xsd">
      <ns2:Nfse><ns2:InfNfse><ns2:Numero>10</ns2:Numero></ns2:InfNfse></ns2:Nfse>
    </ns2:CompNfse>"""
    resultado = extrair_bruto(xml)
    assert resultado == {
        "tipo": None,
        "dados": {"CompNfse": {"Nfse": {"InfNfse": {"Numero": "10"}}}},
    }


def test_tipo_reconhecido_sem_extrator(fixture_xml, monkeypatch):
    monkeypatch.setattr(base, "_REGISTRO", {})
    resultado = extrair_bruto(fixture_xml("nfe/nfce_autorizada.xml"))
    assert resultado["tipo"] is TipoDocumento.NFCE
    assert isinstance(resultado["dados"]["nfeProc"]["NFe"]["infNFe"]["det"], dict)


def test_xml_invalido_continua_sendo_erro():
    with pytest.raises(XMLInvalidoError):
        extrair_bruto("<nfeProc>")


def test_extrair_normal_continua_exigindo_tipo_suportado():
    with pytest.raises(TipoNaoSuportadoError):
        extrair_json("<outro/>")
