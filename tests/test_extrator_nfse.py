import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from extrator_xml_fiscal import TipoDocumento, extrair, extrair_json

BRASILIA = timezone(timedelta(hours=-3))


@pytest.fixture
def nfse(fixture_xml):
    return extrair(fixture_xml("nfse/nfse_nacional.xml"))


def _nfse(dps="", inf=""):
    """NFS-e mínima, para testar trechos isolados."""
    return f"""<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.00">
      <infNFSe Id="NFS1"><nNFSe>1</nNFSe>{inf}
        <DPS versao="1.00"><infDPS Id="DPS1">{dps}</infDPS></DPS>
      </infNFSe>
    </NFSe>"""


def test_identificacao(nfse):
    assert nfse["tipo"] is TipoDocumento.NFSE
    assert nfse["versao"] == "1.00"
    assert nfse["chave"] == "35503082211222333000181000000000007726121234567899"
    assert len(nfse["chave"]) == 50
    assert nfse["numero"] == "77"
    assert nfse["status"] == "100"
    assert nfse["data_processamento"] == datetime(2026, 12, 5, 16, 20, tzinfo=BRASILIA)
    assert nfse["codigo_municipio_incidencia"] == "3550308"
    assert nfse["descricao_tributacao_nacional"].startswith("Elaboracao de programas")


def test_emitente(nfse):
    emitente = nfse["emitente"]
    assert emitente["cnpj"] == "11222333000181"
    assert emitente["inscricao_municipal"] == "12345678"
    assert emitente["email"] == "fiscal@empresa.example"
    assert emitente["endereco"]["codigo_municipio"] == "3550308"
    assert emitente["endereco"]["uf"] == "SP"


def test_valores_calculados(nfse):
    assert nfse["valores"]["base_calculo"] == Decimal("1000.00")
    assert nfse["valores"]["aliquota_issqn"] == Decimal("2.00")
    assert nfse["valores"]["valor_issqn"] == Decimal("20.00")
    assert nfse["valores"]["total_retencoes"] == Decimal("15.00")
    assert nfse["valores"]["valor_liquido"] == Decimal("985.00")
    assert nfse["valores"]["outras_informacoes"] == "VALORES CALCULADOS PELO EMISSOR FICTICIO"


def test_outras_informacoes(nfse):
    assert nfse["outras_informacoes"] == "NFS-E FICTICIA PARA TESTES"


def test_dps(nfse):
    dps = nfse["dps"]
    assert dps["id"] == "DPS355030821122233300018100001000000000000077"
    assert dps["numero"] == "77"
    assert dps["serie"] == "1"
    assert dps["competencia"] == date(2026, 12, 5)
    assert dps["emissao"] == datetime(2026, 12, 5, 16, 19, 30, tzinfo=BRASILIA)
    assert dps["substituicao"] is None


def test_prestador_e_tomador(nfse):
    assert nfse["prestador"]["cnpj"] == "11222333000181"
    assert nfse["prestador"]["regime_tributario"] == {
        "simples_nacional": "1",
        "regime_apuracao_simples": None,
        "regime_especial": "0",
    }

    tomador = nfse["tomador"]
    assert tomador["cnpj"] == "44555666000181"
    assert tomador["nome"] == "CLIENTE FICTICIO INDUSTRIA SA"
    assert "regime_tributario" not in tomador
    assert tomador["endereco"]["logradouro"] == "AVENIDA EXEMPLO"
    assert tomador["endereco"]["nacional"] == {"codigo_municipio": "3106200", "cep": "30000000"}
    assert tomador["endereco"]["exterior"] is None
    assert nfse["intermediario"] is None


def test_servico(nfse):
    assert nfse["servico"] == {
        "codigo_municipio_prestacao": "3550308",
        "codigo_pais_prestacao": None,
        "codigo_tributacao_nacional": "010101",
        "codigo_tributacao_municipal": None,
        "descricao": "DESENVOLVIMENTO DE MODULO DE INTEGRACAO FISCAL - SERVICO FICTICIO",
        "codigo_nbs": "115013000",
        "codigo_interno": None,
        "informacoes_complementares": "CONTRATO FICTICIO 123/2026",
    }


def test_tributacao(nfse):
    valores = nfse["valores_servico"]
    assert valores["valor_servico"] == Decimal("1000.00")
    assert valores["issqn"]["tributacao"] == "1"
    assert valores["issqn"]["retencao"] == "1"
    assert valores["federais"]["pis_cofins"] == {
        "cst": "01",
        "base_calculo": Decimal("1000.00"),
        "aliquota_pis": Decimal("0.65"),
        "aliquota_cofins": Decimal("3.00"),
        "valor_pis": Decimal("6.50"),
        "valor_cofins": Decimal("30.00"),
        "retencao": "2",
    }
    assert valores["federais"]["irrf"] == Decimal("15.00")
    assert valores["federais"]["csll"] is None
    assert valores["tributos_aproximados"]["nao_informados"] == "0"
    assert nfse["ibs_cbs"] is None


def test_tomador_no_exterior_e_intermediario():
    nfse = extrair(
        _nfse(
            dps="""<toma><NIF>AB123</NIF><xNome>FOREIGN CLIENT</xNome>
              <end><endExt><cPais>US</cPais><cEndPost>10001</cEndPost>
                <xCidade>NEW YORK</xCidade><xEstProvReg>NY</xEstProvReg></endExt>
                <xLgr>5TH AVENUE</xLgr><nro>1</nro></end></toma>
            <interm><CPF>12345678909</CPF><xNome>INTERMEDIARIO FICTICIO</xNome></interm>"""
        )
    )
    tomador = nfse["tomador"]
    assert tomador["nif"] == "AB123"
    assert tomador["endereco"]["nacional"] is None
    assert tomador["endereco"]["exterior"] == {
        "codigo_pais": "US",
        "codigo_postal": "10001",
        "cidade": "NEW YORK",
        "estado": "NY",
    }
    assert nfse["intermediario"]["cpf"] == "12345678909"
    assert nfse["intermediario"]["endereco"] is None


def test_substituicao_descontos_e_tributos_aproximados():
    nfse = extrair(
        _nfse(
            dps="""<subst><chSubstda>99</chSubstda><cMotivo>01</cMotivo></subst>
            <valores>
              <vServPrest><vReceb>950.00</vReceb><vServ>1000.00</vServ></vServPrest>
              <vDescCondIncond><vDescIncond>50.00</vDescIncond></vDescCondIncond>
              <trib><tribMun><tribISSQN>1</tribISSQN><pAliq>5.00</pAliq></tribMun>
                <totTrib><vTotTrib><vTotTribFed>100.00</vTotTribFed>
                  <vTotTribEst>0.00</vTotTribEst><vTotTribMun>50.00</vTotTribMun>
                </vTotTrib></totTrib></trib>
            </valores>"""
        )
    )
    assert nfse["dps"]["substituicao"] == {
        "chave_substituida": "99",
        "motivo": "01",
        "descricao": None,
    }
    valores = nfse["valores_servico"]
    assert valores["valor_recebido"] == Decimal("950.00")
    assert valores["desconto_incondicionado"] == Decimal("50.00")
    assert valores["desconto_condicionado"] is None
    assert valores["issqn"]["aliquota"] == Decimal("5.00")
    assert valores["federais"] is None
    assert valores["tributos_aproximados"]["valores"] == {
        "federal": Decimal("100.00"),
        "estadual": Decimal("0.00"),
        "municipal": Decimal("50.00"),
    }


def test_ibs_cbs_fica_bruto():
    nfse = extrair(_nfse(dps="<IBSCBS><cClassTrib>000001</cClassTrib></IBSCBS>"))
    assert nfse["ibs_cbs"] == {"declarado": {"cClassTrib": "000001"}, "calculado": None}


def test_json(fixture_xml):
    dados = json.loads(extrair_json(fixture_xml("nfse/nfse_nacional.xml")))
    assert dados["tipo"] == "NFSe"
    assert dados["valores"]["valor_liquido"] == "985.00"
    assert dados["dps"]["competencia"] == "2026-12-05"
