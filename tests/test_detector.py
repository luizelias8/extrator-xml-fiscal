import pytest

from extrator_xml_fiscal.detector import TipoDocumento, detectar_tipo
from extrator_xml_fiscal.erros import TipoNaoSuportadoError
from extrator_xml_fiscal.leitor import ler_xml


@pytest.mark.parametrize(
    ("fixture", "tipo"),
    [
        ("nfe/nfe_autorizada.xml", TipoDocumento.NFE),
        ("nfe/nfce_autorizada.xml", TipoDocumento.NFCE),
        ("nfe/nfe_sem_protocolo.xml", TipoDocumento.NFE),
        ("cte/cte_autorizado.xml", TipoDocumento.CTE),
        ("cte/cte_os_autorizado.xml", TipoDocumento.CTE_OS),
        ("mdfe/mdfe_autorizado.xml", TipoDocumento.MDFE),
        ("nfse/nfse_nacional.xml", TipoDocumento.NFSE),
        ("nfse/dps_nacional.xml", TipoDocumento.NFSE),
        ("eventos/evento_nfe_cancelamento.xml", TipoDocumento.EVENTO_NFE),
        ("eventos/evento_nfe_cancelamento_proc_canc.xml", TipoDocumento.EVENTO_NFE),
        ("eventos/evento_nfe_cancelamento_canc_nfe.xml", TipoDocumento.EVENTO_NFE),
        ("eventos/evento_nfe_carta_correcao.xml", TipoDocumento.EVENTO_NFE),
        ("eventos/evento_nfe_ciencia_operacao.xml", TipoDocumento.EVENTO_NFE),
        ("eventos/evento_cte_cancelamento.xml", TipoDocumento.EVENTO_CTE),
        ("eventos/evento_mdfe_encerramento.xml", TipoDocumento.EVENTO_MDFE),
        ("eventos/evento_nfse_cancelamento.xml", TipoDocumento.EVENTO_NFSE),
        ("inutilizacao/inut_nfe_pedido.xml", TipoDocumento.INUTILIZACAO_NFE),
        ("inutilizacao/inut_nfe_retorno.xml", TipoDocumento.INUTILIZACAO_NFE),
    ],
)
def test_detecta_tipo_das_fixtures(fixture_xml, fixture, tipo):
    assert detectar_tipo(ler_xml(fixture_xml(fixture))) is tipo


@pytest.mark.parametrize(
    ("xml", "tipo"),
    [
        ("<NFe><infNFe><ide><mod>65</mod></ide></infNFe></NFe>", TipoDocumento.NFCE),
        ("<cteOSProc><CTeOS/></cteOSProc>", TipoDocumento.CTE_OS),
        ("<CTe><infCte/></CTe>", TipoDocumento.CTE),
        ("<MDFe><infMDFe/></MDFe>", TipoDocumento.MDFE),
        ("<eventoCTe><infEvento/></eventoCTe>", TipoDocumento.EVENTO_CTE),
        ("<procEventoMDFe><eventoMDFe/></procEventoMDFe>", TipoDocumento.EVENTO_MDFE),
        ("<procInutNFe><inutNFe/></procInutNFe>", TipoDocumento.INUTILIZACAO_NFE),
        ("<evento><infEvento><chNFe>1</chNFe></infEvento></evento>", TipoDocumento.EVENTO_NFE),
        (
            '<evento><infEvento><pedRegEvento versao="1.00"/></infEvento></evento>',
            TipoDocumento.EVENTO_NFSE,
        ),
        ("<pedRegEvento><infPedReg/></pedRegEvento>", TipoDocumento.EVENTO_NFSE),
    ],
)
def test_detecta_variacoes_de_raiz(xml, tipo):
    assert detectar_tipo(ler_xml(xml)) is tipo


def test_tipo_documento_serializa_como_texto():
    assert TipoDocumento.NFCE == "NFCe"
    assert f"{TipoDocumento.EVENTO_NFE}" == "EventoNFe"


@pytest.mark.parametrize(
    ("dados", "mensagem"),
    [
        ({"enviNFe": {}}, "raiz <enviNFe>"),
        ({"nfeProc": {"NFe": {"infNFe": {"ide": {"mod": "99"}}}}}, "Modelo de NF-e"),
        ({"NFe": None}, "sem infNFe"),
        ({"NFe": {"ChaveNFe": {}, "NumeroNFe": "1"}}, "não é uma NF-e"),
        ({"nfeProc": {"protNFe": {}}}, "raiz <nfeProc> sem infNFe"),
        ({"evento": {"infEvento": {}}}, "chNFe"),
        ({}, "única raiz"),
        ({"a": 1, "b": 2}, "única raiz"),
    ],
)
def test_tipos_nao_suportados(dados, mensagem):
    with pytest.raises(TipoNaoSuportadoError, match=mensagem):
        detectar_tipo(dados)
