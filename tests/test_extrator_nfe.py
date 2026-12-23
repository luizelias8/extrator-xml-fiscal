import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from extrator_xml_fiscal import TipoDocumento, ValorInvalidoError, extrair, extrair_json

BRASILIA = timezone(timedelta(hours=-3))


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
    assert nfe["emissao"] == datetime(2026, 12, 1, 10, 0, tzinfo=BRASILIA)
    assert nfe["natureza_operacao"] == "VENDA DE MERCADORIA"
    assert nfe["tipo_operacao"] == "1"


def test_emitente_e_destinatario(nfe):
    assert nfe["emitente"]["cnpj"] == "11222333000181"
    assert nfe["emitente"]["cpf"] is None
    assert nfe["emitente"]["regime_tributario"] == "3"
    assert nfe["emitente"]["endereco"]["uf"] == "SP"
    assert nfe["emitente"]["endereco"]["cep"] == "01001000"  # texto: preserva o zero
    assert nfe["destinatario"]["nome"] == "CLIENTE FICTICIO INDUSTRIA SA"
    assert nfe["destinatario"]["endereco"]["complemento"] == "GALPAO 3"


def test_itens_e_impostos(nfe):
    assert [i["numero"] for i in nfe["itens"]] == ["1", "2"]
    item = nfe["itens"][1]
    assert item["descricao"] == "CHAVE DE FENDA PHILLIPS"
    assert item["quantidade"] == Decimal("2.0000")
    assert item["valor_unitario"] == Decimal("125")
    assert item["valor_total"] == Decimal("250.00")
    assert item["cfop"] == "6102"

    impostos = item["impostos"]
    assert impostos["tributos_aproximados"] == Decimal("0")
    assert impostos["icms"] == {
        "grupo": "ICMS00",
        "origem": "0",
        "cst": "00",
        "modalidade_base_calculo": "3",
        "base_calculo": Decimal("250.00"),
        "aliquota": Decimal("12.0000"),
        "valor": Decimal("30.00"),
    }
    assert impostos["ipi"] == {"enquadramento": "999", "grupo": "IPINT", "cst": "53"}
    assert impostos["pis"]["grupo"] == "PISAliq"
    assert impostos["cofins"]["valor"] == Decimal("19.00")


def test_ibs_cbs_do_item(nfe):
    ibs_cbs = nfe["itens"][0]["impostos"]["ibs_cbs"]
    assert ibs_cbs["cst"] == "000"
    assert ibs_cbs["classificacao_tributaria"] == "000001"
    assert ibs_cbs["base_calculo"] == Decimal("250.00")
    assert ibs_cbs["ibs_uf"] == {
        "aliquota": Decimal("0.1"),
        "valor": Decimal("0.25"),
        "reducao": None,
    }
    assert ibs_cbs["ibs"] == Decimal("0.25")
    assert ibs_cbs["cbs"] == {"aliquota": Decimal("0.9"), "valor": Decimal("2.25"), "reducao": None}
    assert ibs_cbs["tributacao_regular"] is None


def test_ibs_cbs_com_reducao_e_tributacao_regular(nfe):
    ibs_cbs = nfe["itens"][1]["impostos"]["ibs_cbs"]
    assert ibs_cbs["cst"] == "200"
    assert ibs_cbs["ibs_uf"] == {
        "aliquota": Decimal("0.1"),
        "valor": Decimal("0.10"),
        "reducao": {"percentual": Decimal("60"), "aliquota_efetiva": Decimal("0.04")},
    }
    assert ibs_cbs["ibs_municipal"]["reducao"]["aliquota_efetiva"] == Decimal("0")
    assert ibs_cbs["cbs"] == {
        "aliquota": Decimal("0.9"),
        "valor": Decimal("0.90"),
        "reducao": {"percentual": Decimal("60"), "aliquota_efetiva": Decimal("0.36")},
    }
    assert ibs_cbs["tributacao_regular"] == {
        "cst": "000",
        "classificacao_tributaria": "000001",
        "ibs_uf": {"aliquota_efetiva": Decimal("0.1"), "valor": Decimal("0.25")},
        "ibs_municipal": {"aliquota_efetiva": Decimal("0"), "valor": Decimal("0")},
        "cbs": {"aliquota_efetiva": Decimal("0.9"), "valor": Decimal("2.25")},
    }


def test_totais(nfe):
    totais = nfe["totais"]
    assert totais["produtos"] == Decimal("500.00")
    assert totais["icms"] == Decimal("60.00")
    assert totais["pis"] == Decimal("8.26")
    assert totais["valor_total"] == Decimal("500.00")
    assert totais["ibs_cbs"]["base_calculo"] == Decimal("500.00")
    assert totais["ibs_cbs"]["ibs"]["uf"]["valor"] == Decimal("0.35")
    assert totais["ibs_cbs"]["ibs"]["valor"] == Decimal("0.35")
    assert totais["ibs_cbs"]["cbs"]["valor"] == Decimal("3.15")


def test_totais_batem_com_itens(nfe):
    soma = sum(item["valor_total"] for item in nfe["itens"])
    assert soma == nfe["totais"]["produtos"]


def test_transporte_cobranca_e_pagamento(nfe):
    assert nfe["transporte"]["modalidade_frete"] == "0"
    assert nfe["transporte"]["transportadora"]["cnpj"] == "77888999000181"
    assert nfe["transporte"]["volumes"] == [
        {
            "quantidade": Decimal("12"),
            "especie": "CAIXA",
            "marca": None,
            "numeracao": None,
            "peso_liquido": Decimal("115.000"),
            "peso_bruto": Decimal("120.000"),
            "lacres": ["L0001", "L0002"],
        }
    ]
    assert nfe["cobranca"]["fatura"]["valor_liquido"] == Decimal("500.00")
    assert nfe["cobranca"]["duplicatas"] == [
        {"numero": "001", "vencimento": date(2026, 12, 31), "valor": Decimal("250.00")},
        {"numero": "002", "vencimento": date(2027, 1, 30), "valor": Decimal("250.00")},
    ]
    assert nfe["pagamentos"] == [
        {
            "indicador": "1",
            "forma": "15",
            "descricao": None,
            "valor": Decimal("500.00"),
            "data": None,
            "cnpj_pagamento": None,
            "uf_pagamento": None,
            "cartao": None,
        }
    ]
    assert nfe["informacoes_adicionais"]["contribuinte"] == (
        "DOCUMENTO FICTICIO GERADO PARA TESTES"
    )


def test_observacoes_e_autorizados_xml(nfe):
    adicionais = nfe["informacoes_adicionais"]
    assert adicionais["fisco"] is None
    assert adicionais["observacoes_contribuinte"] == [
        {"campo": "PEDIDO", "texto": "PED-FICTICIO-77"},
        {"campo": "VENDEDOR", "texto": "VENDEDOR FICTICIO"},
    ]
    assert adicionais["observacoes_fisco"] == [
        {"campo": "REGIME", "texto": "OBSERVACAO FICTICIA AO FISCO"}
    ]
    assert nfe["autorizados_xml"] == [{"cnpj": None, "cpf": "12345678909"}]


def test_sem_observacoes_e_autorizados(nfce, fixture_xml):
    assert nfce["autorizados_xml"] == []
    assert nfce["informacoes_adicionais"] is None
    # infAdic só com texto: as listas de observações ficam vazias.
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    inicio = xml.index("<obsCont")
    fim = xml.index("</infAdic>")
    adicionais = extrair(xml[:inicio] + xml[fim:])["informacoes_adicionais"]
    assert adicionais["observacoes_contribuinte"] == []
    assert adicionais["observacoes_fisco"] == []
    assert adicionais["processos_referenciados"] == []


def test_protocolo(nfe):
    assert nfe["protocolo"] == {
        "numero": "135260000000001",
        "chave": "35261211222333000181550010000012341123456784",
        "data_recebimento": datetime(2026, 12, 1, 10, 0, 5, tzinfo=BRASILIA),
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
    assert nfce["troco"] == Decimal("6.50")
    assert nfce["qr_code"].startswith("https://www.nfce.fazenda.sp.gov.br/qrcode?p=3526")
    assert nfce["cobranca"] is None
    assert nfce["transporte"]["transportadora"] is None
    assert nfce["transporte"]["volumes"] == []


def test_nfe_sem_protocolo(nfe_sem_protocolo):
    assert nfe_sem_protocolo["chave"] == "35261211222333000181550010000012351234567891"
    assert nfe_sem_protocolo["protocolo"] is None
    assert nfe_sem_protocolo["saida_entrada"] is None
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
        "aliquota_credito_sn": Decimal("1.25"),
        "valor_credito_sn": Decimal("1.25"),
    }


@pytest.mark.parametrize(
    ("trecho", "mensagem"),
    [
        ("<ide><mod>55</mod><dhEmi>01/12/2026</dhEmi></ide>", "<dhEmi>: Data e hora inválida"),
        ("<ide><mod>55</mod></ide><total><ICMSTot><vNF>1,50</vNF></ICMSTot></total>", "<vNF>"),
    ],
)
def test_valor_malformado_indica_a_tag(trecho, mensagem):
    xml = f'<NFe><infNFe Id="NFe1" versao="4.00">{trecho}</infNFe></NFe>'
    with pytest.raises(ValorInvalidoError, match=mensagem):
        extrair(xml)


def test_extrair_json(fixture_xml):
    texto = extrair_json(fixture_xml("nfe/nfe_autorizada.xml"), indent=2)
    dados = json.loads(texto)
    assert dados["tipo"] == "NFe"
    assert dados["emissao"] == "2026-12-01T10:00:00-03:00"
    assert dados["totais"]["valor_total"] == "500.00"  # Decimal preservado como texto
    assert dados["itens"][0]["impostos"]["icms"]["aliquota"] == "12.0000"
    assert dados["cobranca"]["duplicatas"][0]["vencimento"] == "2026-12-31"
    assert dados["destinatario"]["nome"] == "CLIENTE FICTICIO INDUSTRIA SA"
    assert texto.startswith('{\n  "tipo": "NFe"')


@pytest.mark.parametrize(
    "fixture", ["nfe/nfe_autorizada.xml", "nfe/nfce_autorizada.xml", "nfe/nfe_sem_protocolo.xml"]
)
def test_extrair_json_de_todas_as_fixtures(fixture_xml, fixture):
    json.loads(extrair_json(fixture_xml(fixture)))


def test_valor_total_do_item(nfe):
    assert [item["valor_total_item"] for item in nfe["itens"]] == [Decimal("250.00")] * 2


def test_item_sem_fci_difal_e_devolucao(nfe):
    item = nfe["itens"][0]
    assert item["combustivel"] is None
    assert item["rastreabilidade"] == []
    assert item["declaracoes_importacao"] == []
    assert item["creditos_presumidos"] == []
    assert item["exportacoes"] == []
    assert item["indicador_escala_relevante"] is None
    assert item["codigo_beneficio_fiscal"] is None
    assert item["impostos"]["ii"] is None
    assert item["impostos"]["imposto_seletivo"] is None
    assert item["documento_referenciado"] is None
    assert item["codigo_barras"] is None
    assert item["numero_fci"] is None
    assert item["impostos"]["difal"] is None
    assert item["devolucao"] is None


def _primeiro_item_com(fixture_xml, trocas: dict[str, str]) -> dict:
    """Extrai o item 1 da NF-e depois de inserir trechos no XML."""
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    for antes, novo in trocas.items():
        xml = xml.replace(antes, novo + antes, 1)
    return extrair(xml)["itens"][0]


def test_item_com_fci_difal_e_devolucao(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "</prod>": "<nFCI>12345678-ABCD-1234-ABCD-123456789012</nFCI>",
            "<IBSCBS>": (
                "<ICMSUFDest><vBCUFDest>250.00</vBCUFDest><vBCFCPUFDest>250.00</vBCFCPUFDest>"
                "<pFCPUFDest>2.0000</pFCPUFDest><pICMSUFDest>18.0000</pICMSUFDest>"
                "<pICMSInter>12.00</pICMSInter><pICMSInterPart>100.0000</pICMSInterPart>"
                "<vFCPUFDest>5.00</vFCPUFDest><vICMSUFDest>15.00</vICMSUFDest>"
                "<vICMSUFRemet>0.00</vICMSUFRemet></ICMSUFDest>"
            ),
            "<vItem>": (
                "<impostoDevol><pDevol>50.00</pDevol>"
                "<IPI><vIPIDevol>12.50</vIPIDevol></IPI></impostoDevol>"
            ),
        },
    )
    assert item["numero_fci"] == "12345678-ABCD-1234-ABCD-123456789012"
    assert item["impostos"]["difal"] == {
        "base_calculo": Decimal("250.00"),
        "base_calculo_fcp": Decimal("250.00"),
        "aliquota_fcp": Decimal("2"),
        "aliquota_interna_destino": Decimal("18"),
        "aliquota_interestadual": Decimal("12"),
        "percentual_partilha": Decimal("100"),
        "valor_fcp": Decimal("5.00"),
        "valor_icms_destino": Decimal("15.00"),
        "valor_icms_remetente": Decimal("0"),
    }
    assert item["devolucao"] == {"percentual": Decimal("50"), "ipi_devolvido": Decimal("12.50")}


def test_dados_gerais_novos(nfe):
    assert nfe["codigo_uf"] == "35"
    assert nfe["indicador_intermediador"] == "0"
    assert nfe["documentos_referenciados"] == []
    assert nfe["totais"]["valor_total_com_ibs_cbs"] == Decimal("503.50")
    assert nfe["responsavel_tecnico"] == {
        "cnpj": "99888777000100",
        "contato": "SUPORTE DO EMISSOR FICTICIO",
        "email": "suporte@emissor.example",
        "telefone": "1140000000",
        "id_csrt": None,
        "hash_csrt": None,
    }


def test_documentos_referenciados(fixture_xml):
    chave = "35261211222333000181550010000012341123456784"
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    referencias = (
        f"<NFref><refNFe>{chave}</refNFe></NFref>"
        "<NFref><refNF><cUF>35</cUF><AAMM>2612</AAMM><CNPJ>44555666000181</CNPJ>"
        "<mod>01</mod><serie>1</serie><nNF>10</nNF></refNF></NFref>"
        "<NFref><refNFP><cUF>35</cUF><AAMM>2612</AAMM><CPF>12345678909</CPF>"
        "<IE>ISENTO</IE><mod>04</mod><serie>0</serie><nNF>7</nNF></refNFP></NFref>"
        "<NFref><refECF><mod>2D</mod><nECF>1</nECF><nCOO>123</nCOO></refECF></NFref>"
    )
    xml = xml.replace("</ide>", referencias + "</ide>", 1)
    assert extrair(xml)["documentos_referenciados"] == [
        {"grupo": "refNFe", "chave": chave},
        {
            "grupo": "refNF",
            "codigo_uf": "35",
            "ano_mes": "2612",
            "cnpj": "44555666000181",
            "modelo": "01",
            "serie": "1",
            "numero": "10",
        },
        {
            "grupo": "refNFP",
            "codigo_uf": "35",
            "ano_mes": "2612",
            "cpf": "12345678909",
            "inscricao_estadual": "ISENTO",
            "modelo": "04",
            "serie": "0",
            "numero": "7",
        },
        {"grupo": "refECF", "modelo": "2D", "numero_ecf": "1", "numero_coo": "123"},
    ]


def test_icms_desonerado_com_deducao(fixture_xml):
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    inicio = xml.index("<ICMS00>")
    fim = xml.index("</ICMS00>") + len("</ICMS00>")
    icms40 = (
        "<ICMS40><orig>0</orig><CST>40</CST><vICMSDeson>30.00</vICMSDeson>"
        "<motDesICMS>9</motDesICMS><indDeduzDeson>1</indDeduzDeson></ICMS40>"
    )
    icms = extrair(xml[:inicio] + icms40 + xml[fim:])["itens"][0]["impostos"]["icms"]
    assert icms == {
        "grupo": "ICMS40",
        "origem": "0",
        "cst": "40",
        "valor_desonerado": Decimal("30.00"),
        "motivo_desoneracao": "9",
        "deduz_desoneracao": "1",
    }


def test_ex_tipi_entrega_e_compra(nfe):
    assert nfe["itens"][0]["ex_tipi"] == "01"
    assert nfe["itens"][1]["ex_tipi"] is None
    assert nfe["local_retirada"] is None
    assert nfe["local_entrega"] == {
        "cnpj": "44555666000181",
        "cpf": None,
        "nome": "COMPRADORA FICTICIA - DEPOSITO",
        "inscricao_estadual": None,
        "email": None,
        "endereco": {
            "logradouro": "RUA DO DEPOSITO FICTICIO",
            "numero": "900",
            "complemento": None,
            "bairro": "DISTRITO INDUSTRIAL",
            "codigo_municipio": "3304557",
            "municipio": "RIO DE JANEIRO",
            "uf": "RJ",
            "cep": "20000000",
            "codigo_pais": "1058",
            "pais": "BRASIL",
            "telefone": None,
        },
    }
    assert nfe["compra"] == {"nota_empenho": None, "pedido": "PED-FICTICIO-77", "contrato": None}
    assert nfe["totais"]["retencoes"] is None


def test_retirada_e_retencoes(fixture_xml):
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    retirada = (
        "<retirada><CPF>12345678909</CPF><xNome>PRODUTOR FICTICIO</xNome>"
        "<xLgr>ESTRADA FICTICIA</xLgr><nro>KM 5</nro><xBairro>ZONA RURAL</xBairro>"
        "<cMun>3550308</cMun><xMun>SAO PAULO</xMun><UF>SP</UF></retirada>"
    )
    ret_trib = (
        "<retTrib><vRetPIS>6.50</vRetPIS><vRetCOFINS>30.00</vRetCOFINS>"
        "<vRetCSLL>5.00</vRetCSLL><vBCIRRF>500.00</vBCIRRF><vIRRF>7.50</vIRRF>"
        "</retTrib>"
    )
    xml = xml.replace("<entrega>", retirada + "<entrega>", 1)
    xml = xml.replace("</total>", ret_trib + "</total>", 1)
    nfe = extrair(xml)
    assert nfe["local_retirada"]["cpf"] == "12345678909"
    assert nfe["local_retirada"]["endereco"]["numero"] == "KM 5"
    assert nfe["totais"]["retencoes"] == {
        "pis": Decimal("6.50"),
        "cofins": Decimal("30.00"),
        "csll": Decimal("5.00"),
        "base_calculo_irrf": Decimal("500.00"),
        "irrf": Decimal("7.50"),
        "base_calculo_previdencia": None,
        "previdencia": None,
    }


def test_icms_efetivo(fixture_xml):
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    inicio = xml.index("<ICMS00>")
    fim = xml.index("</ICMS00>") + len("</ICMS00>")
    icms_sn500 = (
        "<ICMSSN500><orig>0</orig><CSOSN>500</CSOSN><vBCSTRet>250.00</vBCSTRet>"
        "<pST>18.0000</pST><vICMSSubstituto>10.00</vICMSSubstituto>"
        "<vICMSSTRet>35.00</vICMSSTRet><pRedBCEfet>0.0000</pRedBCEfet>"
        "<vBCEfet>250.00</vBCEfet><pICMSEfet>18.0000</pICMSEfet>"
        "<vICMSEfet>45.00</vICMSEfet></ICMSSN500>"
    )
    icms = extrair(xml[:inicio] + icms_sn500 + xml[fim:])["itens"][0]["impostos"]["icms"]
    assert icms["grupo"] == "ICMSSN500"
    assert icms["reducao_base_calculo_efetiva"] == Decimal("0")
    assert icms["base_calculo_efetiva"] == Decimal("250.00")
    assert icms["aliquota_efetiva"] == Decimal("18")
    assert icms["valor_efetivo"] == Decimal("45.00")


def test_totais_monofasico_e_estorno(nfe, fixture_xml):
    assert nfe["totais"]["icms_monofasico"] is None
    assert nfe["totais"]["ibs_cbs"]["monofasico"] is None
    assert nfe["totais"]["ibs_cbs"]["estorno_credito"] is None

    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    mono_icms = (
        "<qBCMono>100.0000</qBCMono><vICMSMono>120.00</vICMSMono>"
        "<qBCMonoReten>50.0000</qBCMonoReten><vICMSMonoReten>60.00</vICMSMonoReten>"
        "<qBCMonoRet>10.0000</qBCMonoRet><vICMSMonoRet>12.00</vICMSMonoRet>"
    )
    mono_ibs_cbs = (
        "<gMono><vIBSMono>1.00</vIBSMono><vCBSMono>9.00</vCBSMono>"
        "<vIBSMonoReten>0.50</vIBSMonoReten><vCBSMonoReten>4.50</vCBSMonoReten>"
        "<vIBSMonoRet>0.10</vIBSMonoRet><vCBSMonoRet>0.90</vCBSMonoRet></gMono>"
        "<gEstornoCred><vIBSEstCred>0.20</vIBSEstCred><vCBSEstCred>1.80</vCBSEstCred>"
        "</gEstornoCred>"
    )
    xml = xml.replace("<vProd>500.00</vProd>", mono_icms + "<vProd>500.00</vProd>", 1)
    xml = xml.replace("</IBSCBSTot>", mono_ibs_cbs + "</IBSCBSTot>", 1)
    totais = extrair(xml)["totais"]
    assert totais["quantidade_base_monofasico"] == Decimal("100")
    assert totais["icms_monofasico"] == Decimal("120.00")
    assert totais["icms_monofasico_retencao"] == Decimal("60.00")
    assert totais["icms_monofasico_retido"] == Decimal("12.00")
    assert totais["ibs_cbs"]["monofasico"] == {
        "ibs": Decimal("1.00"),
        "cbs": Decimal("9.00"),
        "ibs_retencao": Decimal("0.50"),
        "cbs_retencao": Decimal("4.50"),
        "ibs_retido": Decimal("0.10"),
        "cbs_retido": Decimal("0.90"),
    }
    assert totais["ibs_cbs"]["estorno_credito"] == {
        "ibs": Decimal("0.20"),
        "cbs": Decimal("1.80"),
    }


def test_item_com_combustivel(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "</prod>": (
                "<comb><cProdANP>820101034</cProdANP>"
                "<descANP>OLEO DIESEL B S10 - COMUM</descANP>"
                "<qTemp>10.0000</qTemp><UFCons>SP</UFCons>"
                "<CIDE><qBCProd>10.0000</qBCProd><vAliqProd>0.0000</vAliqProd>"
                "<vCIDE>0.00</vCIDE></CIDE>"
                "<encerrante><nBico>3</nBico><nBomba>1</nBomba><nTanque>2</nTanque>"
                "<vEncIni>1000.000</vEncIni><vEncFin>1010.000</vEncFin></encerrante>"
                "<pBio>15.0000</pBio>"
                "<origComb><indImport>0</indImport><cUFOrig>35</cUFOrig>"
                "<pOrig>100.0000</pOrig></origComb></comb>"
            ),
        },
    )
    assert item["combustivel"] == {
        "codigo_anp": "820101034",
        "descricao_anp": "OLEO DIESEL B S10 - COMUM",
        "percentual_glp": None,
        "percentual_gas_natural_nacional": None,
        "percentual_gas_natural_importado": None,
        "valor_partida": None,
        "codif": None,
        "quantidade_temperatura_ambiente": Decimal("10"),
        "uf_consumo": "SP",
        "percentual_biodiesel": Decimal("15"),
        "cide": {
            "base_calculo_quantidade": Decimal("10"),
            "aliquota": Decimal("0"),
            "valor": Decimal("0"),
        },
        "encerrante": {
            "bico": "3",
            "bomba": "1",
            "tanque": "2",
            "valor_inicial": Decimal("1000"),
            "valor_final": Decimal("1010"),
        },
        "origens": [
            {"indicador_importacao": "0", "codigo_uf_origem": "35", "percentual": Decimal("100")}
        ],
    }


def test_item_com_escala_beneficio_selo_e_importacao(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "<CFOP>6102": (
                "<indEscala>N</indEscala><CNPJFab>44555666000181</CNPJFab><cBenef>SP000000</cBenef>"
            ),
            "<IPINT>": "<qSelo>5</qSelo>",
            "<PIS>": (
                "<II><vBC>250.00</vBC><vDespAdu>10.00</vDespAdu>"
                "<vII>25.00</vII><vIOF>1.00</vIOF></II>"
            ),
        },
    )
    assert item["indicador_escala_relevante"] == "N"
    assert item["cnpj_fabricante"] == "44555666000181"
    assert item["codigo_beneficio_fiscal"] == "SP000000"
    assert item["impostos"]["ipi"]["quantidade_selo"] == Decimal("5")
    assert item["impostos"]["ii"] == {
        "base_calculo": Decimal("250.00"),
        "despesas_aduaneiras": Decimal("10.00"),
        "valor": Decimal("25.00"),
        "iof": Decimal("1.00"),
    }


def test_icms_monofasico_do_item(fixture_xml):
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    inicio = xml.index("<ICMS00>")
    fim = xml.index("</ICMS00>") + len("</ICMS00>")
    icms61 = (
        "<ICMS61><orig>0</orig><CST>61</CST><qBCMonoRet>100.0000</qBCMonoRet>"
        "<adRemICMSRet>1.1200</adRemICMSRet><vICMSMonoRet>112.00</vICMSMonoRet></ICMS61>"
    )
    icms = extrair(xml[:inicio] + icms61 + xml[fim:])["itens"][0]["impostos"]["icms"]
    assert icms == {
        "grupo": "ICMS61",
        "origem": "0",
        "cst": "61",
        "quantidade_base_monofasico_retido": Decimal("100"),
        "aliquota_ad_rem_retido": Decimal("1.12"),
        "valor_monofasico_retido": Decimal("112.00"),
    }


def test_tipo_nota_debito(nfe, fixture_xml):
    assert nfe["tipo_nota_debito"] is None
    assert nfe["tipo_nota_credito"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    xml = xml.replace("<indFinal>", "<tpNFDebito>01</tpNFDebito><indFinal>", 1)
    assert extrair(xml)["tipo_nota_debito"] == "01"


def test_imposto_seletivo(nfe, fixture_xml):
    assert nfe["totais"]["imposto_seletivo"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    seletivo = (
        "<IS><CSTIS>000</CSTIS><cClassTribIS>000001</cClassTribIS><vBCIS>250.00</vBCIS>"
        "<pIS>10.0000</pIS><uTrib>CX</uTrib><qTrib>10.0000</qTrib><vIS>25.00</vIS></IS>"
    )
    xml = xml.replace("<IBSCBS>", seletivo + "<IBSCBS>", 1)
    xml = xml.replace("<IBSCBSTot>", "<ISTot><vIS>25.00</vIS></ISTot><IBSCBSTot>", 1)
    nota = extrair(xml)
    assert nota["itens"][0]["impostos"]["imposto_seletivo"] == {
        "cst": "000",
        "classificacao_tributaria": "000001",
        "base_calculo": Decimal("250.00"),
        "aliquota": Decimal("10"),
        "aliquota_especifica": None,
        "unidade_tributavel": "CX",
        "quantidade_tributavel": Decimal("10"),
        "valor": Decimal("25.00"),
    }
    assert nota["itens"][1]["impostos"]["imposto_seletivo"] is None
    assert nota["totais"]["imposto_seletivo"] == Decimal("25.00")


def test_item_com_codigo_barras_st_destino_e_documento_referenciado(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "<NCM>73181500": "<cBarra>COD-BARRAS-01</cBarra>",
            "<uTrib>CX": "<cBarraTrib>COD-BARRAS-TRIB-01</cBarraTrib>",
            "</ICMS00>": "<vBCSTDest>100.00</vBCSTDest><vICMSSTDest>18.00</vICMSSTDest>",
            "<vItem>": (
                "<DFeReferenciado>"
                "<chaveAcesso>35261211222333000181550010000012341123456784</chaveAcesso>"
                "<nItem>1</nItem></DFeReferenciado>"
            ),
        },
    )
    assert item["codigo_barras"] == "COD-BARRAS-01"
    assert item["codigo_barras_tributavel"] == "COD-BARRAS-TRIB-01"
    assert item["impostos"]["icms"]["base_calculo_st_destino"] == Decimal("100.00")
    assert item["impostos"]["icms"]["valor_st_destino"] == Decimal("18.00")
    assert item["documento_referenciado"] == {
        "chave": "35261211222333000181550010000012341123456784",
        "item": "1",
    }


def test_contingencia_pagamento_e_csrt(nfe, fixture_xml):
    assert nfe["data_contingencia"] is None
    assert nfe["justificativa_contingencia"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    trocas = {
        "</ide>": (
            "<dhCont>2026-12-01T09:00:00-03:00</dhCont>"
            "<xJust>SEFAZ FORA DO AR NO MOMENTO DA EMISSAO</xJust>"
        ),
        "</detPag>": (
            "<CNPJPag>11222333000181</CNPJPag><UFPag>SP</UFPag>"
            "<card><tpIntegra>1</tpIntegra><CNPJ>77888999000181</CNPJ><tBand>01</tBand>"
            "<cAut>123456</cAut><CNPJReceb>11222333000181</CNPJReceb>"
            "<idTermPag>TERM01</idTermPag></card>"
        ),
        "</infRespTec>": "<idCSRT>01</idCSRT><hashCSRT>RklDVElDSU8tSEFTSA==</hashCSRT>",
    }
    for antes, novo in trocas.items():
        xml = xml.replace(antes, novo + antes, 1)
    nota = extrair(xml)
    assert nota["data_contingencia"] == datetime(2026, 12, 1, 9, 0, tzinfo=BRASILIA)
    assert nota["justificativa_contingencia"] == "SEFAZ FORA DO AR NO MOMENTO DA EMISSAO"
    pagamento = nota["pagamentos"][0]
    assert pagamento["cnpj_pagamento"] == "11222333000181"
    assert pagamento["uf_pagamento"] == "SP"
    assert pagamento["cartao"] == {
        "tipo_integracao": "1",
        "cnpj_credenciadora": "77888999000181",
        "bandeira": "01",
        "autorizacao": "123456",
        "cnpj_recebedor": "11222333000181",
        "terminal_pagamento": "TERM01",
    }
    assert nota["responsavel_tecnico"]["id_csrt"] == "01"
    assert nota["responsavel_tecnico"]["hash_csrt"] == "RklDVElDSU8tSEFTSA=="


def test_item_com_rastreabilidade(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "</prod>": (
                "<rastro><nLote>LOTE-A</nLote><qLote>6.000</qLote>"
                "<dFab>2026-10-01</dFab><dVal>2028-10-01</dVal></rastro>"
                "<rastro><nLote>LOTE-B</nLote><qLote>4.000</qLote>"
                "<dFab>2026-11-01</dFab><dVal>2028-11-01</dVal><cAgreg>7891234</cAgreg></rastro>"
            ),
        },
    )
    assert item["rastreabilidade"] == [
        {
            "lote": "LOTE-A",
            "quantidade": Decimal("6"),
            "data_fabricacao": date(2026, 10, 1),
            "data_validade": date(2028, 10, 1),
            "codigo_agregacao": None,
        },
        {
            "lote": "LOTE-B",
            "quantidade": Decimal("4"),
            "data_fabricacao": date(2026, 11, 1),
            "data_validade": date(2028, 11, 1),
            "codigo_agregacao": "7891234",
        },
    ]


def test_item_com_declaracao_importacao(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "<indTot>": (
                "<DI><nDI>2612345678</nDI><dDI>2026-11-20</dDI>"
                "<xLocDesemb>SANTOS</xLocDesemb><UFDesemb>SP</UFDesemb>"
                "<dDesemb>2026-11-25</dDesemb><tpViaTransp>1</tpViaTransp>"
                "<vAFRMM>12.50</vAFRMM><tpIntermedio>1</tpIntermedio>"
                "<cExportador>EXP001</cExportador>"
                "<adi><nAdicao>1</nAdicao><nSeqAdic>1</nSeqAdic>"
                "<cFabricante>FAB001</cFabricante></adi>"
                "<adi><nAdicao>1</nAdicao><nSeqAdic>2</nSeqAdic>"
                "<cFabricante>FAB002</cFabricante><vDescDI>5.00</vDescDI></adi></DI>"
            ),
        },
    )
    assert item["declaracoes_importacao"] == [
        {
            "numero": "2612345678",
            "data_registro": date(2026, 11, 20),
            "local_desembaraco": "SANTOS",
            "uf_desembaraco": "SP",
            "data_desembaraco": date(2026, 11, 25),
            "via_transporte": "1",
            "valor_afrmm": Decimal("12.50"),
            "forma_intermediacao": "1",
            "cnpj_adquirente": None,
            "cpf_adquirente": None,
            "uf_adquirente": None,
            "codigo_exportador": "EXP001",
            "adicoes": [
                {
                    "numero": "1",
                    "sequencia": "1",
                    "codigo_fabricante": "FAB001",
                    "desconto": None,
                    "numero_drawback": None,
                },
                {
                    "numero": "1",
                    "sequencia": "2",
                    "codigo_fabricante": "FAB002",
                    "desconto": Decimal("5.00"),
                    "numero_drawback": None,
                },
            ],
        }
    ]


def test_exportacao(nfe, fixture_xml):
    assert nfe["exportacao"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    xml = xml.replace(
        "<indTot>",
        "<detExport><nDraw>20260000001</nDraw></detExport>"
        "<detExport><exportInd><nRE>260000000001</nRE>"
        "<chNFe>35261244555666000181550010000000011000000014</chNFe>"
        "<qExport>10.0000</qExport></exportInd></detExport><indTot>",
        1,
    )
    xml = xml.replace(
        "<compra>",
        "<exporta><UFSaidaPais>SP</UFSaidaPais><xLocExporta>PORTO DE SANTOS</xLocExporta>"
        "</exporta><compra>",
        1,
    )
    nota = extrair(xml)
    assert nota["itens"][0]["exportacoes"] == [
        {"numero_drawback": "20260000001", "exportacao_indireta": None},
        {
            "numero_drawback": None,
            "exportacao_indireta": {
                "registro_exportacao": "260000000001",
                "chave": "35261244555666000181550010000000011000000014",
                "quantidade": Decimal("10"),
            },
        },
    ]
    assert nota["exportacao"] == {
        "uf_saida": "SP",
        "local_exportacao": "PORTO DE SANTOS",
        "local_despacho": None,
    }


def test_processo_referenciado_e_municipio_ibs(nfe, fixture_xml):
    assert nfe["codigo_municipio_fato_gerador_ibs"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    xml = xml.replace("<tpImp>", "<cMunFGIBS>3550308</cMunFGIBS><tpImp>", 1)
    xml = xml.replace(
        "</infAdic>",
        "<procRef><nProc>0001234-56.2026.8.26.0100</nProc><indProc>1</indProc>"
        "<tpAto>08</tpAto></procRef></infAdic>",
        1,
    )
    nota = extrair(xml)
    assert nota["codigo_municipio_fato_gerador_ibs"] == "3550308"
    assert nota["informacoes_adicionais"]["processos_referenciados"] == [
        {"numero": "0001234-56.2026.8.26.0100", "origem": "1", "tipo_ato": "08"}
    ]


def test_item_com_credito_presumido(fixture_xml):
    item = _primeiro_item_com(
        fixture_xml,
        {
            "<CFOP>6102": (
                "<gCred><cCredPresumido>SP000001</cCredPresumido>"
                "<pCredPresumido>2.0000</pCredPresumido>"
                "<vCredPresumido>5.00</vCredPresumido></gCred>"
            ),
        },
    )
    assert item["creditos_presumidos"] == [
        {"codigo": "SP000001", "percentual": Decimal("2"), "valor": Decimal("5.00")}
    ]


def test_intermediador_e_data_prevista_entrega(nfe, fixture_xml):
    assert nfe["intermediador"] is None
    assert nfe["data_prevista_entrega"] is None
    xml = fixture_xml("nfe/nfe_autorizada.xml").read_text(encoding="utf-8")
    xml = xml.replace("<tpNF>", "<dPrevEntrega>2026-12-10</dPrevEntrega><tpNF>", 1)
    xml = xml.replace(
        "</pag>",
        "</pag><infIntermed><CNPJ>77888999000181</CNPJ>"
        "<idCadIntTran>LOJA-FICTICIA</idCadIntTran></infIntermed>",
        1,
    )
    nota = extrair(xml)
    assert nota["data_prevista_entrega"] == date(2026, 12, 10)
    assert nota["intermediador"] == {"cnpj": "77888999000181", "identificador": "LOJA-FICTICIA"}
