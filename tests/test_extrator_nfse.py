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
    assert nfse["valores"]["tipo_beneficio_municipal"] == "1"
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
        "comercio_exterior": {
            "modo_prestacao": "1",
            "vinculo": "0",
            "moeda": "220",
            "valor_servico_moeda": Decimal("200.00"),
            "apoio_comex_prestador": "01",
            "apoio_comex_tomador": "01",
            "movimentacao_temporaria_bens": "1",
            "numero_di": "2600000001",
            "numero_re": "260000000001",
            "compartilhar_mdic": "0",
        },
        "obra": {
            "inscricao_imobiliaria": "000111222",
            "codigo": None,
            "endereco": {
                "cep": "01001000",
                "logradouro": "RUA DA OBRA FICTICIA",
                "numero": "500",
                "complemento": "LOTE 2",
                "bairro": "CENTRO",
                "exterior": None,
            },
        },
        "atividade_evento": None,
        "documento_tecnico": "ART-FICTICIA-1",
        "documento_referencia": "DOC-REF-FICTICIO",
        "pedido": {"numero": "PEDIDO-123", "itens": ["ITEM-1", "ITEM-2"]},
        "informacoes_complementares": "CONTRATO FICTICIO 123/2026",
    }


def _servico_de(fixture_xml, trecho_serv: str) -> dict:
    """Extrai o serviço da fixture trocando o conteúdo depois de `cServ`."""
    xml = fixture_xml("nfse/nfse_nacional.xml").read_text(encoding="utf-8")
    inicio = xml.index("</cServ>") + len("</cServ>")
    fim = xml.index("</serv>")
    return extrair(xml[:inicio] + trecho_serv + xml[fim:])["servico"]


def test_servico_atividade_evento_e_um_item_de_pedido(fixture_xml):
    servico = _servico_de(
        fixture_xml,
        """<atvEvento><xNome>FEIRA FICTICIA</xNome><dtIni>2026-12-01</dtIni>
        <dtFim>2026-12-03</dtFim><idAtvEvt>EVT-1</idAtvEvt></atvEvento>
        <infoCompl><gItemPed><xItemPed>UNICO</xItemPed></gItemPed></infoCompl>""",
    )
    assert servico["atividade_evento"] == {
        "descricao": "FEIRA FICTICIA",
        "data_inicio": date(2026, 12, 1),
        "data_fim": date(2026, 12, 3),
        "identificacao": "EVT-1",
        "endereco": None,
    }
    # Um único item continua sendo lista; pedido sem número fica com None.
    assert servico["pedido"] == {"numero": None, "itens": ["UNICO"]}
    assert servico["obra"] is None
    assert servico["comercio_exterior"] is None


def test_servico_sem_grupos_opcionais(fixture_xml):
    servico = _servico_de(fixture_xml, "")
    for campo in ("comercio_exterior", "obra", "atividade_evento", "pedido"):
        assert servico[campo] is None
    assert servico["informacoes_complementares"] is None


def test_obra_com_codigo_e_endereco_no_exterior(fixture_xml):
    servico = _servico_de(
        fixture_xml,
        """<obra><cObra>OBRA-9</cObra></obra>
        <atvEvento><xNome>CONGRESSO</xNome><dtIni>2026-12-01</dtIni><dtFim>2026-12-01</dtFim>
        <end><endExt><cEndPost>10001</cEndPost><xCidade>NEW YORK</xCidade>
        <xEstProvReg>NY</xEstProvReg></endExt><xLgr>5TH AVENUE</xLgr><nro>1</nro>
        <xBairro>MANHATTAN</xBairro></end></atvEvento>""",
    )
    assert servico["obra"] == {"inscricao_imobiliaria": None, "codigo": "OBRA-9", "endereco": None}
    endereco = servico["atividade_evento"]["endereco"]
    assert endereco["cep"] is None
    assert endereco["logradouro"] == "5TH AVENUE"
    assert endereco["exterior"] == {
        "codigo_pais": None,
        "codigo_postal": "10001",
        "cidade": "NEW YORK",
        "estado": "NY",
    }


def test_tributacao(nfse):
    valores = nfse["valores_servico"]
    assert valores["valor_servico"] == Decimal("1000.00")
    assert valores["issqn"]["tributacao"] == "1"
    assert valores["issqn"]["retencao"] == "1"
    assert valores["issqn"]["beneficio_municipal"] == {
        "numero": "35503080100001",
        "valor_reducao_base": Decimal("100.00"),
        "percentual_reducao_base": None,
    }
    assert valores["issqn"]["exigibilidade_suspensa"] is None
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


def test_ibs_cbs_declarado(nfse):
    assert nfse["ibs_cbs"]["declarado"] == {
        "finalidade": "0",
        "consumidor_final": "0",
        "codigo_operacao": "100301",
        "tipo_operacao": None,
        "tipo_ente_governamental": None,
        "indicador_destinatario": "0",
        "cst": "000",
        "classificacao_tributaria": "000001",
        "destinatario": None,
        "imovel": None,
        "reembolsos": [
            {
                "tipo": "01",
                "descricao_tipo": None,
                "valor": Decimal("150.00"),
                "data_emissao": date(2026, 11, 20),
                "data_competencia": date(2026, 11, 1),
                "fornecedor": {
                    "cnpj": "44555666000181",
                    "cpf": None,
                    "nif": None,
                    "motivo_sem_nif": None,
                    "nome": "FORNECEDOR FICTICIO LTDA",
                },
                "documento": {
                    "grupo": "dFeNacional",
                    "tipo_chave": "1",
                    "descricao_tipo_chave": "NFS-e",
                    "chave": "1234567890",
                },
            }
        ],
    }


def test_ibs_cbs_calculado(nfse):
    assert nfse["ibs_cbs"]["calculado"] == {
        "codigo_localidade_incidencia": "3550308",
        "localidade_incidencia": "SAO PAULO",
        "percentual_redutor": None,
        "base_calculo": Decimal("850.00"),
        "valor_reembolsos": Decimal("150.00"),
        "ibs_uf": {
            "aliquota": Decimal("0.10"),
            "percentual_reducao": None,
            "aliquota_efetiva": Decimal("0.10"),
            "valor": Decimal("0.85"),
        },
        "ibs_municipal": {
            "aliquota": Decimal("0"),
            "percentual_reducao": None,
            "aliquota_efetiva": Decimal("0"),
            "valor": Decimal("0"),
        },
        "cbs": {
            "aliquota": Decimal("0.90"),
            "percentual_reducao": None,
            "aliquota_efetiva": Decimal("0.90"),
            "valor": Decimal("7.65"),
        },
        "ibs": Decimal("0.85"),
        "valor_total_com_ibs_cbs": Decimal("1008.50"),
        "compra_governamental": None,
    }


def test_ibs_cbs_calculado_com_reducao_e_compra_governamental():
    nfse = extrair(
        _nfse(
            inf="""<IBSCBS><cLocalidadeIncid>3550308</cLocalidadeIncid>
            <pRedutor>0.30</pRedutor>
            <valores><vBC>100.00</vBC>
              <uf><pIBSUF>0.10</pIBSUF><pRedAliqUF>60.00</pRedAliqUF>
                <pAliqEfetUF>0.04</pAliqEfetUF></uf>
              <mun><pIBSMun>0.00</pIBSMun><pRedAliqMun>60.00</pRedAliqMun>
                <pAliqEfetMun>0.00</pAliqEfetMun></mun>
              <fed><pCBS>0.90</pCBS><pRedAliqCBS>60.00</pRedAliqCBS>
                <pAliqEfetCBS>0.36</pAliqEfetCBS></fed></valores>
            <totCIBS><vTotNF>100.40</vTotNF>
              <gIBS><vIBSTot>0.04</vIBSTot><gIBSUFTot><vIBSUF>0.04</vIBSUF></gIBSUFTot>
                <gIBSMunTot><vIBSMun>0.00</vIBSMun></gIBSMunTot></gIBS>
              <gCBS><vCBS>0.36</vCBS></gCBS>
              <gTribCompraGov><pIBSUF>0.05</pIBSUF><vIBSUF>0.05</vIBSUF>
                <pIBSMun>0.00</pIBSMun><vIBSMun>0.00</vIBSMun>
                <pCBS>0.50</pCBS><vCBS>0.50</vCBS></gTribCompraGov></totCIBS>
            </IBSCBS>"""
        )
    )
    calculado = nfse["ibs_cbs"]["calculado"]
    assert calculado["percentual_redutor"] == Decimal("0.30")
    assert calculado["ibs_uf"] == {
        "aliquota": Decimal("0.10"),
        "percentual_reducao": Decimal("60"),
        "aliquota_efetiva": Decimal("0.04"),
        "valor": Decimal("0.04"),
    }
    assert calculado["cbs"]["percentual_reducao"] == Decimal("60")
    assert calculado["compra_governamental"] == {
        "ibs_uf": {"aliquota": Decimal("0.05"), "valor": Decimal("0.05")},
        "ibs_municipal": {"aliquota": Decimal("0"), "valor": Decimal("0")},
        "cbs": {"aliquota": Decimal("0.50"), "valor": Decimal("0.50")},
    }
    assert nfse["ibs_cbs"]["declarado"] is None


def test_sem_ibs_cbs():
    assert extrair(_nfse())["ibs_cbs"] is None


def test_ibs_cbs_declarado_com_destinatario_e_imovel():
    nfse = extrair(
        _nfse(
            dps="""<IBSCBS><finNFSe>0</finNFSe><cIndOp>100301</cIndOp>
            <tpOper>1</tpOper><tpEnteGov>2</tpEnteGov><indDest>1</indDest>
            <dest><CPF>12345678909</CPF><xNome>DESTINATARIO FICTICIO</xNome>
              <end><endNac><cMun>3550308</cMun><CEP>01001000</CEP></endNac>
              <xLgr>RUA A</xLgr><nro>1</nro><xBairro>CENTRO</xBairro></end></dest>
            <imovel><cCIB>CIB-FICTICIO</cCIB></imovel>
            <valores><trib><gIBSCBS><CST>200</CST><cClassTrib>200001</cClassTrib>
            </gIBSCBS></trib></valores></IBSCBS>"""
        )
    )
    declarado = nfse["ibs_cbs"]["declarado"]
    assert declarado["tipo_operacao"] == "1"
    assert declarado["tipo_ente_governamental"] == "2"
    assert declarado["destinatario"]["cpf"] == "12345678909"
    assert declarado["destinatario"]["endereco"]["nacional"] == {
        "codigo_municipio": "3550308",
        "cep": "01001000",
    }
    assert declarado["imovel"] == {"cib": "CIB-FICTICIO", "endereco": None}
    assert declarado["reembolsos"] == []
    assert nfse["ibs_cbs"]["calculado"] is None


def test_json(fixture_xml):
    dados = json.loads(extrair_json(fixture_xml("nfse/nfse_nacional.xml")))
    assert dados["tipo"] == "NFSe"
    assert dados["valores"]["valor_liquido"] == "985.00"
    assert dados["dps"]["competencia"] == "2026-12-05"


def test_issqn_com_exigibilidade_suspensa(fixture_xml):
    xml = fixture_xml("nfse/nfse_nacional.xml").read_text(encoding="utf-8")
    inicio = xml.index("<BM>")
    fim = xml.index("</BM>") + len("</BM>")
    xml = (
        xml[:inicio]
        + "<exigSusp><tpSusp>1</tpSusp><nProcesso>000123420268260000</nProcesso></exigSusp>"
        + xml[fim:]
    )
    issqn = extrair(xml)["valores_servico"]["issqn"]
    assert issqn["exigibilidade_suspensa"] == {
        "tipo": "1",
        "numero_processo": "000123420268260000",
    }
    assert issqn["beneficio_municipal"] is None


def test_dps_sem_nfse(nfse, fixture_xml):
    dps = extrair(fixture_xml("nfse/dps_nacional.xml"))
    assert dps["tipo"] is TipoDocumento.NFSE
    # Dados gerados pela autorização: ausentes.
    for campo in ("versao", "chave", "numero", "status", "data_processamento"):
        assert dps[campo] is None
    assert dps["emitente"] is None
    assert dps["valores"] is None
    assert dps["ibs_cbs"]["calculado"] is None
    # O que o prestador declarou: igual ao da NFS-e autorizada.
    for campo in ("dps", "prestador", "tomador", "intermediario", "servico", "valores_servico"):
        assert dps[campo] == nfse[campo]
    assert dps["ibs_cbs"]["declarado"] == nfse["ibs_cbs"]["declarado"]
