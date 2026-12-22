import json

import pytest

from extrator_xml_fiscal import TipoDocumento, extrair


@pytest.fixture
def nfe(fixture_xml):
    return extrair(fixture_xml("nfe/nfe_autorizada.xml"))


@pytest.fixture
def nfce(fixture_xml):
    return extrair(fixture_xml("nfe/nfce_autorizada.xml"))


@pytest.fixture
def nfe_sem_protocolo(fixture_xml):
    return extrair(fixture_xml("nfe/nfe_sem_protocolo.xml"))


def test_identificacao(nfe):
    assert nfe["tipo"] is TipoDocumento.NFE
    assert nfe["versao"] == "4.00"
    assert nfe["chave"] == "35261211222333000181550010000012341123456784"
    assert nfe["modelo"] == "55"
    assert nfe["serie"] == "1"
    assert nfe["numero"] == "1234"
    assert nfe["emissao"] == "2026-12-01T10:00:00-03:00"
    assert nfe["natureza_operacao"] == "VENDA DE MERCADORIA"
    assert nfe["tipo_operacao"] == "1"


def test_emitente_e_destinatario(nfe):
    assert nfe["emitente"]["cnpj"] == "11222333000181"
    assert nfe["emitente"]["cpf"] is None
    assert nfe["emitente"]["regime_tributario"] == "3"
    assert nfe["emitente"]["endereco"]["uf"] == "SP"
    assert nfe["destinatario"]["nome"] == "CLIENTE FICTICIO INDUSTRIA SA"
    assert nfe["destinatario"]["endereco"]["complemento"] == "GALPAO 3"


def test_itens_e_impostos(nfe):
    assert [i["numero"] for i in nfe["itens"]] == ["1", "2"]
    item = nfe["itens"][1]
    assert item["descricao"] == "CHAVE DE FENDA PHILLIPS"
    assert item["quantidade"] == "2.0000"
    assert item["valor_total"] == "250.00"

    impostos = item["impostos"]
    assert impostos["icms"] == {
        "grupo": "ICMS00",
        "origem": "0",
        "cst": "00",
        "modalidade_base_calculo": "3",
        "base_calculo": "250.00",
        "aliquota": "12.0000",
        "valor": "30.00",
    }
    assert impostos["ipi"] == {"enquadramento": "999", "grupo": "IPINT", "cst": "53"}
    assert impostos["pis"]["grupo"] == "PISAliq"
    assert impostos["cofins"]["valor"] == "19.00"


def test_ibs_cbs_do_item(nfe):
    ibs_cbs = nfe["itens"][0]["impostos"]["ibs_cbs"]
    assert ibs_cbs["cst"] == "000"
    assert ibs_cbs["classificacao_tributaria"] == "000001"
    assert ibs_cbs["ibs_uf"] == {"aliquota": "0.1000", "valor": "0.25"}
    assert ibs_cbs["cbs"] == {"aliquota": "0.9000", "valor": "2.25"}


def test_totais(nfe):
    totais = nfe["totais"]
    assert totais["produtos"] == "500.00"
    assert totais["icms"] == "60.00"
    assert totais["pis"] == "8.26"
    assert totais["valor_total"] == "500.00"
    assert totais["ibs_cbs"]["base_calculo"] == "500.00"
    assert totais["ibs_cbs"]["ibs"]["uf"]["valor"] == "0.50"
    assert totais["ibs_cbs"]["ibs"]["valor"] == "0.50"
    assert totais["ibs_cbs"]["cbs"]["valor"] == "4.50"


def test_transporte_cobranca_e_pagamento(nfe):
    assert nfe["transporte"]["modalidade_frete"] == "0"
    assert nfe["transporte"]["transportadora"]["cnpj"] == "77888999000181"
    assert nfe["transporte"]["volumes"] == [
        {
            "quantidade": "12",
            "especie": "CAIXA",
            "marca": None,
            "numeracao": None,
            "peso_liquido": "115.000",
            "peso_bruto": "120.000",
        }
    ]
    assert nfe["cobranca"]["fatura"]["valor_liquido"] == "500.00"
    assert [d["vencimento"] for d in nfe["cobranca"]["duplicatas"]] == [
        "2026-12-31",
        "2027-01-30",
    ]
    assert nfe["pagamentos"] == [
        {
            "indicador": "1",
            "forma": "15",
            "descricao": None,
            "valor": "500.00",
            "data": None,
            "cartao": None,
        }
    ]
    assert nfe["informacoes_adicionais"]["contribuinte"] == (
        "DOCUMENTO FICTICIO GERADO PARA TESTES"
    )


def test_protocolo(nfe):
    assert nfe["protocolo"] == {
        "numero": "135260000000001",
        "chave": "35261211222333000181550010000012341123456784",
        "data_recebimento": "2026-12-01T10:00:05-03:00",
        "status": "100",
        "motivo": "Autorizado o uso da NF-e",
        "ambiente": "1",
        "versao_aplicativo": "SP_NFE_PL009_V4",
    }


def test_nfce_com_item_unico_sem_destinatario(nfce):
    assert nfce["tipo"] is TipoDocumento.NFCE
    assert nfce["modelo"] == "65"
    assert nfce["destinatario"] is None
    assert len(nfce["itens"]) == 1
    assert nfce["itens"][0]["descricao"] == "CAFE ESPRESSO"
    assert nfce["itens"][0]["impostos"]["ipi"] is None
    assert nfce["itens"][0]["impostos"]["ibs_cbs"] is None
    assert nfce["pagamentos"][0]["forma"] == "01"
    assert nfce["troco"] == "6.50"
    assert nfce["qr_code"].startswith("https://www.nfce.fazenda.sp.gov.br/qrcode?p=3526")
    assert nfce["cobranca"] is None
    assert nfce["transporte"]["transportadora"] is None
    assert nfce["transporte"]["volumes"] == []


def test_nfe_sem_protocolo(nfe_sem_protocolo):
    assert nfe_sem_protocolo["chave"] == "35261211222333000181550010000012351234567891"
    assert nfe_sem_protocolo["protocolo"] is None
    assert nfe_sem_protocolo["destinatario"]["cpf"] == "12345678909"
    assert nfe_sem_protocolo["destinatario"]["cnpj"] is None
    assert nfe_sem_protocolo["itens"][0]["impostos"]["icms"] == {
        "grupo": "ICMS40",
        "origem": "0",
        "cst": "41",
    }
    assert nfe_sem_protocolo["itens"][0]["impostos"]["pis"] == {"grupo": "PISNT", "cst": "08"}
    assert nfe_sem_protocolo["totais"]["ibs_cbs"] is None
    assert nfe_sem_protocolo["totais"]["icms_desonerado"] is None
    assert nfe_sem_protocolo["qr_code"] is None


def test_icms_simples_nacional():
    xml = """<NFe><infNFe Id="NFe1" versao="4.00"><ide><mod>55</mod></ide>
      <det nItem="1"><prod/><imposto><ICMS><ICMSSN101>
        <orig>0</orig><CSOSN>101</CSOSN><pCredSN>1.25</pCredSN><vCredICMSSN>1.25</vCredICMSSN>
      </ICMSSN101></ICMS></imposto></det></infNFe></NFe>"""
    icms = extrair(xml)["itens"][0]["impostos"]["icms"]
    assert icms == {
        "grupo": "ICMSSN101",
        "origem": "0",
        "csosn": "101",
        "aliquota_credito_sn": "1.25",
        "valor_credito_sn": "1.25",
    }


@pytest.mark.parametrize(
    "fixture", ["nfe/nfe_autorizada.xml", "nfe/nfce_autorizada.xml", "nfe/nfe_sem_protocolo.xml"]
)
def test_resultado_serializa_em_json(fixture_xml, fixture):
    json.dumps(extrair(fixture_xml(fixture)), ensure_ascii=False)
