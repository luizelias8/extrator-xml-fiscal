import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from extrator_xml_fiscal import TipoDocumento, ValorInvalidoError, extrair, extrair_json

BRASILIA = timezone(timedelta(hours=-3))


@pytest.fixture
def mdfe(fixture_xml):
    return extrair(fixture_xml("mdfe/mdfe_autorizado.xml"))


def _mdfe_sem_protocolo(ide="", modal="", doc="", extra=""):
    """MDF-e mínimo com raiz MDFe (sem mdfeProc), para testar trechos isolados."""
    return f"""<MDFe xmlns="http://www.portalfiscal.inf.br/mdfe">
      <infMDFe Id="MDFe35261277888999000181580010000000461456789014" versao="3.00">
        <ide><mod>58</mod><nMDF>46</nMDF><modal>1</modal>{ide}</ide>
        <emit><CNPJ>77888999000181</CNPJ></emit>
        <infModal versaoModal="3.00">{modal}</infModal>
        <infDoc>{doc}</infDoc>
        {extra}
      </infMDFe>
    </MDFe>"""


def test_identificacao(mdfe):
    assert mdfe["tipo"] is TipoDocumento.MDFE
    assert mdfe["versao"] == "3.00"
    assert mdfe["chave"] == "35261277888999000181580010000000451456789019"
    assert mdfe["modelo"] == "58"
    assert mdfe["numero"] == "45"
    assert mdfe["modal"] == "1"
    assert mdfe["tipo_emitente"] == "1"
    assert mdfe["emissao"] == datetime(2026, 12, 1, 12, 0, tzinfo=BRASILIA)
    assert mdfe["inicio_viagem"] == datetime(2026, 12, 1, 13, 0, tzinfo=BRASILIA)


def test_rota(mdfe):
    assert mdfe["uf_inicio"] == "SP"
    assert mdfe["uf_fim"] == "MG"
    assert mdfe["municipios_carregamento"] == [
        {"codigo_municipio": "3550308", "municipio": "SAO PAULO"}
    ]
    assert mdfe["percurso"] == []


def test_emitente(mdfe):
    emitente = mdfe["emitente"]
    assert emitente["cnpj"] == "77888999000181"
    assert emitente["nome"] == "TRANSPORTADORA FICTICIA LTDA"
    assert emitente["endereco"]["municipio"] == "SAO PAULO"
    assert emitente["endereco"]["email"] is None


def test_modal_rodoviario(mdfe):
    rodo = mdfe["rodoviario"]
    assert rodo["rntrc"] == "12345678"
    assert rodo["contratantes"][0]["cnpj"] == "11222333000181"

    tracao = rodo["veiculo_tracao"]
    assert tracao["placa"] == "ABC1D23"
    assert tracao["tara"] == 8000
    assert tracao["capacidade_kg"] == 14000
    assert tracao["tipo_rodado"] == "02"
    assert tracao["condutores"] == [{"nome": "JOSE DA SILVA FICTICIO", "cpf": "12345678909"}]

    assert len(rodo["reboques"]) == 1
    assert rodo["reboques"][0]["placa"] == "XYZ9A87"
    assert rodo["reboques"][0]["capacidade_m3"] == 90
    assert "tipo_rodado" not in rodo["reboques"][0]

    # o rodoviário é detalhado, então não se repete em dados_modal
    assert mdfe["dados_modal"] is None


def test_descargas(mdfe):
    assert mdfe["descargas"] == [
        {
            "codigo_municipio": "3106200",
            "municipio": "BELO HORIZONTE",
            "ctes": [
                {
                    "chave": "35261277888999000181570010000008901345678907",
                    "segundo_codigo_barras": None,
                    "reentrega": None,
                }
            ],
            "nfes": [],
            "mdfes": [],
        }
    ]


def test_seguro(mdfe):
    assert mdfe["seguros"] == [
        {
            "responsavel": {"tipo": "1", "cnpj": "77888999000181", "cpf": None},
            "seguradora": {"nome": "SEGURADORA FICTICIA SA", "cnpj": "99888777000100"},
            "apolice": "APOLICE123",
            "averbacoes": ["AVERB0001", "AVERB0002"],
        }
    ]


def test_totais_e_demais_grupos(mdfe):
    assert mdfe["totais"] == {
        "quantidade_ctes": 1,
        "quantidade_nfes": None,
        "quantidade_mdfes": None,
        "valor_carga": Decimal("500.00"),
        "unidade": "01",
        "quantidade_carga": Decimal("120.0000"),
    }
    assert mdfe["produto_predominante"]["tipo_carga"] == "05"
    assert mdfe["lacres"] == ["LACRE001"]
    assert mdfe["autorizados_xml"] == []
    assert mdfe["informacoes_adicionais"]["contribuinte"].startswith("MDF-E EMITIDO")
    assert mdfe["qr_code"].startswith("https://dfe-portal.svrs.rs.gov.br/mdfe/qrCode")


def test_protocolo(mdfe):
    assert mdfe["protocolo"]["numero"] == "935260000000200"
    assert mdfe["protocolo"]["status"] == "100"
    assert mdfe["protocolo"]["data_recebimento"] == datetime(2026, 12, 1, 12, 0, 4, tzinfo=BRASILIA)


def test_sem_protocolo_com_percurso_e_nfes():
    mdfe = extrair(
        _mdfe_sem_protocolo(
            ide="<UFIni>SP</UFIni><UFFim>BA</UFFim><infPercurso><UFPer>MG</UFPer></infPercurso>",
            modal="<rodo><veicTracao><placa>ABC1D23</placa></veicTracao></rodo>",
            doc="<infMunDescarga><cMunDescarga>2927408</cMunDescarga>"
            "<infNFe><chNFe>1</chNFe></infNFe><infNFe><chNFe>2</chNFe></infNFe>"
            "</infMunDescarga>",
        )
    )
    assert mdfe["protocolo"] is None
    assert mdfe["qr_code"] is None
    assert mdfe["percurso"] == ["MG"]  # uma UF só continua sendo lista
    assert [n["chave"] for n in mdfe["descargas"][0]["nfes"]] == ["1", "2"]
    assert mdfe["seguros"] == []
    assert mdfe["totais"] is None
    assert mdfe["informacoes_adicionais"] is None


def test_rodoviario_completo():
    mdfe = extrair(
        _mdfe_sem_protocolo(
            modal="""<rodo>
              <infANTT>
                <RNTRC>12345678</RNTRC>
                <infCIOT><CIOT>123456789012</CIOT><CNPJ>11222333000181</CNPJ></infCIOT>
                <valePed><disp>
                  <CNPJForn>44555666000181</CNPJForn><CNPJPg>11222333000181</CNPJPg>
                  <nCompra>9876</nCompra><vValePed>45.90</vValePed>
                </disp></valePed>
              </infANTT>
              <veicTracao>
                <placa>ABC1D23</placa>
                <prop><CPF>12345678909</CPF><RNTRC>87654321</RNTRC><xNome>FULANO</xNome>
                  <tpProp>0</tpProp></prop>
                <condutor><xNome>A</xNome><CPF>1</CPF></condutor>
                <condutor><xNome>B</xNome><CPF>2</CPF></condutor>
              </veicTracao>
              <lacRodo><nLacre>L1</nLacre></lacRodo>
            </rodo>""",
        )
    )
    rodo = mdfe["rodoviario"]
    assert rodo["ciots"] == [{"ciot": "123456789012", "cnpj": "11222333000181", "cpf": None}]
    assert rodo["vale_pedagio"][0]["valor"] == Decimal("45.90")
    assert rodo["vale_pedagio"][0]["numero_compra"] == "9876"
    tracao = rodo["veiculo_tracao"]
    assert tracao["proprietario"]["cpf"] == "12345678909"
    assert tracao["proprietario"]["tipo"] == "0"
    assert [c["nome"] for c in tracao["condutores"]] == ["A", "B"]
    assert rodo["reboques"] == []
    assert rodo["lacres"] == ["L1"]


def test_outros_modais_ficam_brutos():
    mdfe = extrair(
        _mdfe_sem_protocolo(
            modal="<aereo><nac>1234</nac><matr>PRABC</matr><nVoo>AB1234</nVoo></aereo>"
        )
    )
    assert mdfe["rodoviario"] is None
    assert mdfe["dados_modal"] == {"aereo": {"nac": "1234", "matr": "PRABC", "nVoo": "AB1234"}}


def test_inteiro_invalido_indica_a_tag():
    xml = _mdfe_sem_protocolo(extra="<tot><qCTe>1.5</qCTe></tot>")
    with pytest.raises(ValorInvalidoError, match="<qCTe>"):
        extrair(xml)


def test_json(fixture_xml):
    dados = json.loads(extrair_json(fixture_xml("mdfe/mdfe_autorizado.xml")))
    assert dados["tipo"] == "MDFe"
    assert dados["totais"]["valor_carga"] == "500.00"
    assert dados["totais"]["quantidade_ctes"] == 1
    assert dados["rodoviario"]["veiculo_tracao"]["tara"] == 8000
