from datetime import datetime, timedelta, timezone

from extrator_xml_fiscal import TipoDocumento, extrair

BRASILIA = timezone(timedelta(hours=-3))

IDENTIFICACAO = {
    "ambiente": "1",
    "codigo_uf": "35",
    "ano": "26",
    "cnpj": "11222333000181",
    "cpf": None,
    "modelo": "55",
    "serie": "1",
    "numero_inicial": "1240",
    "numero_final": "1242",
}

RETORNO = {
    "id": "ID135260000012345",
    "ambiente": "1",
    "versao_aplicativo": "SP_NFE_FICTICIO",
    "status": "102",
    "motivo": "Inutilizacao de numero homologado",
    "codigo_uf": "35",
    "data_recebimento": datetime(2026, 12, 10, 8, 30, tzinfo=BRASILIA),
    "protocolo": "135260000012345",
}

JUSTIFICATIVA = "FALHA FICTICIA NO SISTEMA EMISSOR PULOU A NUMERACAO"


def _sem_declaracao(texto: str) -> str:
    return texto.split("?>", 1)[1].strip()


def test_pedido(fixture_xml):
    inutilizacao = extrair(fixture_xml("inutilizacao/inut_nfe_pedido.xml"))
    assert inutilizacao == {
        "tipo": TipoDocumento.INUTILIZACAO_NFE,
        "versao": "4.00",
        "id": "ID35261122233300018155001000001240000001242",
        **IDENTIFICACAO,
        "justificativa": JUSTIFICATIVA,
        "retorno": None,
    }


def test_retorno_sem_pedido(fixture_xml):
    # Só a resposta da SEFAZ: a identificação vem dela e não há justificativa.
    inutilizacao = extrair(fixture_xml("inutilizacao/inut_nfe_retorno.xml"))
    assert inutilizacao["tipo"] is TipoDocumento.INUTILIZACAO_NFE
    assert inutilizacao["id"] is None
    assert {k: inutilizacao[k] for k in IDENTIFICACAO} == IDENTIFICACAO
    assert inutilizacao["justificativa"] is None
    assert inutilizacao["retorno"] == RETORNO


def test_pedido_e_retorno_juntos(fixture_xml):
    pedido = _sem_declaracao(fixture_xml("inutilizacao/inut_nfe_pedido.xml").read_text("utf-8"))
    retorno = _sem_declaracao(fixture_xml("inutilizacao/inut_nfe_retorno.xml").read_text("utf-8"))
    xml = (
        '<procInutNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">'
        f"{pedido}{retorno}</procInutNFe>"
    )
    inutilizacao = extrair(xml)
    assert inutilizacao["id"] == "ID35261122233300018155001000001240000001242"
    assert inutilizacao["justificativa"] == JUSTIFICATIVA
    assert inutilizacao["retorno"] == RETORNO
