import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from extrator_xml_fiscal import TipoDocumento, extrair, extrair_json

BRASILIA = timezone(timedelta(hours=-3))


@pytest.fixture
def cte(fixture_xml):
    return extrair(fixture_xml("cte/cte_autorizado.xml"))


@pytest.fixture
def cte_os(fixture_xml):
    return extrair(fixture_xml("cte/cte_os_autorizado.xml"))


def test_identificacao(cte):
    assert cte["tipo"] is TipoDocumento.CTE
    assert cte["chave"] == "35261277888999000181570010000008901345678907"
    assert cte["modelo"] == "57"
    assert cte["numero"] == "890"
    assert cte["cfop"] == "6353"
    assert cte["emissao"] == datetime(2026, 12, 1, 11, 30, tzinfo=BRASILIA)
    assert cte["modal"] == "01"
    assert cte["tipo_cte"] == "0"


def test_rota(cte):
    assert cte["inicio_prestacao"] == {
        "codigo_municipio": "3550308",
        "municipio": "SAO PAULO",
        "uf": "SP",
    }
    assert cte["fim_prestacao"]["municipio"] == "BELO HORIZONTE"
    assert cte["fim_prestacao"]["uf"] == "MG"


def test_participantes(cte):
    assert cte["emitente"]["cnpj"] == "77888999000181"
    assert cte["remetente"]["cnpj"] == "11222333000181"
    assert cte["destinatario"]["cnpj"] == "44555666000181"
    assert cte["destinatario"]["endereco"]["uf"] == "MG"
    assert cte["expedidor"] is None
    assert cte["recebedor"] is None


def test_tomador_resolvido_pelo_indicador(cte):
    # toma3/toma = 0: o tomador é o remetente
    tomador = cte["tomador"]
    assert tomador["papel"] == "remetente"
    assert tomador["cnpj"] == "11222333000181"
    assert tomador["endereco"]["municipio"] == "SAO PAULO"


def test_valores_e_impostos(cte):
    assert cte["valores"] == {
        "valor_total": Decimal("350.00"),
        "valor_receber": Decimal("350.00"),
        "componentes": [
            {"nome": "FRETE PESO", "valor": Decimal("300.00")},
            {"nome": "PEDAGIO", "valor": Decimal("50.00")},
        ],
    }
    assert cte["impostos"]["icms"] == {
        "grupo": "ICMS00",
        "cst": "00",
        "base_calculo": Decimal("350.00"),
        "aliquota": Decimal("12.00"),
        "valor": Decimal("42.00"),
    }
    assert cte["impostos"]["ibs_cbs"] is None


def test_carga_e_documentos(cte):
    carga = cte["carga"]
    assert carga["valor"] == Decimal("500.00")
    assert carga["produto_predominante"] == "MERCADORIAS DIVERSAS"
    assert carga["quantidades"] == [
        {"unidade": "01", "tipo_medida": "PESO BRUTO", "quantidade": Decimal("120.0000")},
        {"unidade": "03", "tipo_medida": "VOLUMES", "quantidade": Decimal("12.0000")},
    ]
    assert cte["documentos"]["nfes"] == [
        {
            "chave": "35261211222333000181550010000012341123456784",
            "pin": None,
            "previsao_entrega": None,
        }
    ]
    assert cte["documentos"]["notas_papel"] == []
    assert cte["servico"] is None


def test_modal_complemento_e_protocolo(cte):
    assert cte["dados_modal"] == {"rodo": {"RNTRC": "12345678"}}
    assert cte["observacoes"] == "DOCUMENTO FICTICIO GERADO PARA TESTES"
    assert cte["qr_code"].startswith("https://dfe-portal.svrs.rs.gov.br/cte/qrCode")
    assert cte["protocolo"]["numero"] == "135260000000100"
    assert cte["protocolo"]["status"] == "100"
    assert cte["protocolo"]["data_recebimento"] == datetime(2026, 12, 1, 11, 30, 4, tzinfo=BRASILIA)


def test_cte_os(cte_os):
    assert cte_os["tipo"] is TipoDocumento.CTE_OS
    assert cte_os["modelo"] == "67"
    assert cte_os["chave"] == "35261277888999000181670010000000121567890123"
    assert cte_os["tipo_servico"] == "6"
    assert cte_os["tomador"]["papel"] == "tomador"
    assert cte_os["tomador"]["cnpj"] == "11222333000181"
    assert cte_os["tomador"]["email"] == "fiscal@empresa.example"
    assert cte_os["remetente"] is None
    assert cte_os["carga"] is None
    assert cte_os["servico"] == {
        "descricao": "FRETAMENTO DE ONIBUS PARA EVENTO CORPORATIVO",
        "quantidade": Decimal("40.0000"),
    }
    assert cte_os["valores"]["valor_total"] == Decimal("1800.00")
    assert cte_os["dados_modal"] == {"rodoOS": {"TAF": "123456789012"}}
    assert cte_os["protocolo"]["numero"] == "135260000000300"


@pytest.mark.parametrize(
    ("indicador", "papel", "cnpj"),
    [
        ("0", "remetente", "11111111000111"),
        ("1", "expedidor", "22222222000122"),
        ("2", "recebedor", "33333333000133"),
        ("3", "destinatario", "44444444000144"),
    ],
)
def test_tomador_para_cada_indicador(indicador, papel, cnpj):
    xml = f"""<CTe><infCte Id="CTe1" versao="4.00">
      <ide><mod>57</mod><toma3><toma>{indicador}</toma></toma3></ide>
      <rem><CNPJ>11111111000111</CNPJ></rem><exped><CNPJ>22222222000122</CNPJ></exped>
      <receb><CNPJ>33333333000133</CNPJ></receb><dest><CNPJ>44444444000144</CNPJ></dest>
    </infCte></CTe>"""
    tomador = extrair(xml)["tomador"]
    assert tomador["papel"] == papel
    assert tomador["cnpj"] == cnpj


def test_tomador_outros_toma4():
    xml = """<CTe><infCte Id="CTe1" versao="4.00"><ide><mod>57</mod>
      <toma4><toma>4</toma><CPF>12345678909</CPF><xNome>TERCEIRO FICTICIO</xNome>
        <enderToma><xMun>CAMPINAS</xMun><UF>SP</UF></enderToma></toma4>
    </ide></infCte></CTe>"""
    tomador = extrair(xml)["tomador"]
    assert tomador["papel"] == "outros"
    assert tomador["cpf"] == "12345678909"
    assert tomador["endereco"]["municipio"] == "CAMPINAS"


def test_cte_sem_protocolo_e_complementar():
    xml = """<CTe><infCte Id="CTe1" versao="4.00"><ide><mod>57</mod><tpCTe>1</tpCTe></ide>
      <infCteComp><chCTe>35261277888999000181570010000008901345678907</chCTe></infCteComp>
    </infCte></CTe>"""
    cte = extrair(xml)
    assert cte["protocolo"] is None
    assert cte["tomador"] is None
    assert cte["ctes_complementados"] == ["35261277888999000181570010000008901345678907"]


def test_complemento(cte):
    assert cte["caracteristica_transporte"] == "ENTREGA AGENDADA"
    assert cte["caracteristica_servico"] is None
    assert cte["funcionario_emissor"] == "EMISSOR FICTICIO"
    assert cte["fluxo"] == {"origem": "SAO", "passagens": ["CPS"], "destino": "BHZ", "rota": None}
    assert cte["prazo_entrega"] == {
        "tipo_data": "2",
        "data_programada": date(2026, 12, 3),
        "data_inicial": None,
        "data_final": None,
        "tipo_hora": "0",
        "hora_programada": None,
        "hora_inicial": None,
        "hora_final": None,
    }
    assert cte["municipio_origem_calculo"] == "SAO PAULO"
    assert cte["municipio_destino_calculo"] == "BELO HORIZONTE"
    assert cte["observacoes_contribuinte"] == []
    assert cte["observacoes_fisco"] == [
        {"campo": "REGIME", "texto": "OBSERVACAO FICTICIA AO FISCO"}
    ]


def test_prazo_entrega_no_periodo_e_no_intervalo():
    xml = """<CTe><infCte Id="CTe1" versao="4.00"><ide><mod>57</mod></ide><compl>
      <fluxo><xOrig>SAO</xOrig><xDest>BHZ</xDest></fluxo>
      <Entrega><noPeriodo><tpPer>4</tpPer><dIni>2026-12-03</dIni><dFim>2026-12-05</dFim>
      </noPeriodo><noInter><tpHor>4</tpHor><hIni>08:00:00</hIni><hFim>12:00:00</hFim>
      </noInter></Entrega></compl></infCte></CTe>"""
    cte = extrair(xml)
    assert cte["prazo_entrega"] == {
        "tipo_data": "4",
        "data_programada": None,
        "data_inicial": date(2026, 12, 3),
        "data_final": date(2026, 12, 5),
        "tipo_hora": "4",
        "hora_programada": None,
        "hora_inicial": "08:00:00",
        "hora_final": "12:00:00",
    }
    assert cte["fluxo"]["passagens"] == []


def test_sem_complemento():
    cte = extrair(
        """<CTe><infCte Id="CTe1" versao="4.00"><ide><mod>57</mod></ide></infCte></CTe>"""
    )
    assert cte["fluxo"] is None
    assert cte["prazo_entrega"] is None
    assert cte["observacoes_fisco"] == []


def test_cobranca_autorizados_e_responsavel_tecnico(cte):
    assert cte["codigo_uf"] == "35"
    assert cte["cobranca"] == {
        "fatura": {
            "numero": "890",
            "valor_original": Decimal("350.00"),
            "desconto": Decimal("0"),
            "valor_liquido": Decimal("350.00"),
        },
        "duplicatas": [
            {"numero": "001", "vencimento": date(2027, 1, 5), "valor": Decimal("350.00")}
        ],
    }
    assert cte["autorizados_xml"] == [{"cnpj": "44555666000181", "cpf": None}]
    assert cte["responsavel_tecnico"]["cnpj"] == "99888777000100"
    assert cte["cte_substituido"] is None
    assert cte["impostos"]["valor_total_com_ibs_cbs"] is None


def test_cte_substituto_e_valor_total_com_ibs_cbs(fixture_xml):
    xml = fixture_xml("cte/cte_autorizado.xml").read_text(encoding="utf-8")
    substituido = "35261277888999000181570010000008891345678901"
    xml = xml.replace(
        "</cobr>",
        f"</cobr><infCteSub><chCte>{substituido}</chCte>"
        "<indAlteraToma>1</indAlteraToma></infCteSub>",
        1,
    )
    xml = xml.replace("</ICMS>", "</ICMS><vTotDFe>350.00</vTotDFe>", 1)
    cte = extrair(xml)
    assert cte["cte_substituido"] == {"chave": substituido, "altera_tomador": "1"}
    assert cte["impostos"]["valor_total_com_ibs_cbs"] == Decimal("350.00")


def test_cobranca_so_com_vencimento():
    # Nos CT-e reais, a fatura costuma vir vazia e a duplicata só com o vencimento.
    xml = """<CTe><infCte Id="CTe1" versao="4.00"><ide><mod>57</mod></ide>
      <infCTeNorm><cobr><fat/><dup><dVenc>2027-01-05</dVenc></dup></cobr></infCTeNorm>
    </infCte></CTe>"""
    assert extrair(xml)["cobranca"] == {
        "fatura": None,
        "duplicatas": [{"numero": None, "vencimento": date(2027, 1, 5), "valor": None}],
    }


@pytest.mark.parametrize("fixture", ["cte/cte_autorizado.xml", "cte/cte_os_autorizado.xml"])
def test_extrair_json(fixture_xml, fixture):
    json.loads(extrair_json(fixture_xml(fixture)))
