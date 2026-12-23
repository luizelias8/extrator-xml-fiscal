from datetime import date, datetime, timedelta, timezone

import pytest

from extrator_xml_fiscal import TipoDocumento, extrair
from extrator_xml_fiscal.erros import TipoNaoSuportadoError

BRASILIA = timezone(timedelta(hours=-3))
CHAVE_NFE = "35261211222333000181550010000012341123456784"


def test_cancelamento_nfe(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_nfe_cancelamento.xml"))
    assert evento["tipo"] is TipoDocumento.EVENTO_NFE
    assert evento["tipo_evento"] == "110111"
    assert evento["descricao"] == "Cancelamento"
    assert evento["chave"] == CHAVE_NFE
    assert evento["sequencia"] == "1"
    assert evento["versao_evento"] == "1.00"
    assert evento["data_evento"] == datetime(2026, 12, 1, 15, 0, tzinfo=BRASILIA)
    assert evento["autor"] == {"cnpj": "11222333000181", "cpf": None}
    assert evento["detalhes"] == {
        "protocolo_autorizacao": "135260000000001",
        "justificativa": "PEDIDO CANCELADO PELO CLIENTE ANTES DO ENVIO DA MERCADORIA",
    }
    retorno = evento["retorno"]
    assert retorno["status"] == "135"
    assert retorno["protocolo"] == "135260000000010"
    assert retorno["data_registro"] == datetime(2026, 12, 1, 15, 0, 3, tzinfo=BRASILIA)
    assert retorno["cnpj_destinatario"] == "44555666000181"


def test_cancelamento_nfe_no_envelope_proc_canc(fixture_xml):
    padrao = extrair(fixture_xml("eventos/evento_nfe_cancelamento.xml"))
    proc_canc = extrair(fixture_xml("eventos/evento_nfe_cancelamento_proc_canc.xml"))
    canc_nfe = extrair(fixture_xml("eventos/evento_nfe_cancelamento_canc_nfe.xml"))
    assert proc_canc == padrao
    assert canc_nfe == padrao


def test_canc_nfe_usa_retorno_de_ret_canc_nfe():
    xml = (
        "<procCancNFe><cancNFe><procEventoNFe><evento><infEvento>"
        "<chNFe>1</chNFe><tpEvento>110111</tpEvento>"
        "</infEvento></evento></procEventoNFe></cancNFe>"
        "<retCancNFe><retEnvEvento><retEvento><infEvento><cStat>135</cStat>"
        "</infEvento></retEvento></retEnvEvento></retCancNFe></procCancNFe>"
    )
    assert extrair(xml)["retorno"]["status"] == "135"


def test_proc_canc_desconhecido_da_erro():
    with pytest.raises(TipoNaoSuportadoError, match="procCancNFe não reconhecido"):
        extrair("<procCancNFe><outro/></procCancNFe>")


def test_proc_canc_sem_resposta_tem_retorno_nulo():
    xml = (
        "<procCancNFe><envEvento><evento versao='1.00'><infEvento>"
        "<chNFe>1</chNFe><tpEvento>110111</tpEvento>"
        "</infEvento></evento></envEvento></procCancNFe>"
    )
    evento = extrair(xml)
    assert evento["chave"] == "1"
    assert evento["descricao"] == "Cancelamento"
    assert evento["retorno"] is None


def test_carta_correcao_nfe(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_nfe_carta_correcao.xml"))
    assert evento["descricao"] == "Carta de Correção"
    assert evento["detalhes"]["correcao"].startswith("ONDE SE LE GALPAO 3")
    assert evento["detalhes"]["condicoes_uso"].startswith("A Carta de Correcao")


def test_ciencia_operacao_autor_destinatario(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_nfe_ciencia_operacao.xml"))
    assert evento["tipo_evento"] == "210210"
    assert evento["descricao"] == "Ciência da Operação"
    assert evento["orgao"] == "91"  # Ambiente Nacional
    assert evento["autor"]["cnpj"] == "44555666000181"
    assert evento["detalhes"] == {}


def test_cancelamento_cte_desembrulha_grupo(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_cte_cancelamento.xml"))
    assert evento["tipo"] is TipoDocumento.EVENTO_CTE
    assert evento["chave"] == "35261277888999000181570010000008901345678907"
    assert evento["detalhes"] == {
        "protocolo_autorizacao": "135260000000100",
        "justificativa": "PRESTACAO NAO REALIZADA POR DESISTENCIA DO REMETENTE",
    }
    assert evento["retorno"]["motivo"] == "Evento registrado e vinculado ao CT-e"


def test_encerramento_mdfe(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_mdfe_encerramento.xml"))
    assert evento["tipo"] is TipoDocumento.EVENTO_MDFE
    assert evento["descricao"] == "Encerramento"
    assert evento["detalhes"] == {
        "protocolo_autorizacao": "935260000000200",
        "data_encerramento": date(2026, 12, 2),
        "uf": "31",
        "codigo_municipio": "3106200",
    }


def test_evento_nfe_sem_envelope_nao_tem_retorno():
    xml = f"""<evento versao="1.00"><infEvento Id="ID110111{CHAVE_NFE}01">
      <chNFe>{CHAVE_NFE}</chNFe><tpEvento>110111</tpEvento><nSeqEvento>1</nSeqEvento>
      <dhEvento>2026-12-01T15:00:00-03:00</dhEvento>
      <detEvento versao="1.00"><descEvento>Cancelamento</descEvento><xJust>X</xJust></detEvento>
    </infEvento></evento>"""
    evento = extrair(xml)
    assert evento["tipo"] is TipoDocumento.EVENTO_NFE
    assert evento["chave"] == CHAVE_NFE
    assert evento["detalhes"] == {"justificativa": "X"}
    assert evento["retorno"] is None


def test_carta_correcao_cte_com_correcoes():
    xml = """<eventoCTe versao="4.00"><infEvento><chCTe>1</chCTe><tpEvento>110110</tpEvento>
      <detEvento versaoEvento="4.00"><evCCeCTe>
        <descEvento>Carta de Correcao</descEvento>
        <infCorrecao><grupoAlterado>compl</grupoAlterado><campoAlterado>xObs</campoAlterado>
          <valorAlterado>NOVA OBSERVACAO</valorAlterado></infCorrecao>
        <xCondUso>Condicoes...</xCondUso>
      </evCCeCTe></detEvento></infEvento></eventoCTe>"""
    evento = extrair(xml)
    assert evento["descricao"] == "Carta de Correção"
    assert evento["detalhes"]["correcoes"] == [
        {"grupo": "compl", "campo": "xObs", "valor": "NOVA OBSERVACAO", "item": None}
    ]
    assert evento["detalhes"]["condicoes_uso"] == "Condicoes..."


def test_inclusao_condutor_mdfe():
    xml = """<eventoMDFe versao="3.00"><infEvento><chMDFe>1</chMDFe><tpEvento>110114</tpEvento>
      <detEvento versaoEvento="3.00"><evIncCondutorMDFe>
        <descEvento>Inclusao Condutor</descEvento>
        <condutor><xNome>MARIA FICTICIA</xNome><CPF>12345678909</CPF></condutor>
      </evIncCondutorMDFe></detEvento></infEvento></eventoMDFe>"""
    evento = extrair(xml)
    assert evento["descricao"] == "Inclusão de Condutor"
    assert evento["detalhes"] == {"condutor": {"nome": "MARIA FICTICIA", "cpf": "12345678909"}}


def test_evento_desconhecido_usa_descricao_e_tags_originais():
    xml = f"""<procEventoNFe versao="1.00"><evento versao="1.00"><infEvento>
      <chNFe>{CHAVE_NFE}</chNFe><tpEvento>999999</tpEvento>
      <detEvento versao="1.00"><descEvento>Evento Futuro</descEvento>
        <xCampoNovo>valor</xCampoNovo><xJust>motivo</xJust></detEvento>
    </infEvento></evento></procEventoNFe>"""
    evento = extrair(xml)
    assert evento["descricao"] == "Evento Futuro"
    assert evento["detalhes"] == {"xCampoNovo": "valor", "justificativa": "motivo"}
    assert evento["retorno"] is None


@pytest.mark.parametrize(
    ("tipo_evento", "raiz", "descricao"),
    [
        ("110112", "eventoMDFe", "Encerramento"),
        ("110112", "evento", "Cancelamento por Substituição"),
    ],
)
def test_mesmo_codigo_tem_descricao_por_documento(tipo_evento, raiz, descricao):
    chave = "chMDFe" if raiz == "eventoMDFe" else "chNFe"
    xml = f"""<{raiz}><infEvento><{chave}>1</{chave}><tpEvento>{tipo_evento}</tpEvento>
      </infEvento></{raiz}>"""
    assert extrair(xml)["descricao"] == descricao
