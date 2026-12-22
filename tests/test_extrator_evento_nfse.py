from datetime import datetime, timedelta, timezone

from extrator_xml_fiscal import TipoDocumento, extrair

BRASILIA = timezone(timedelta(hours=-3))
CHAVE = "35503082211222333000181000000000007726121234567899"


def test_cancelamento(fixture_xml):
    evento = extrair(fixture_xml("eventos/evento_nfse_cancelamento.xml"))
    assert evento["tipo"] is TipoDocumento.EVENTO_NFSE
    assert evento["versao"] == "1.00"
    assert evento["id"] == f"PRE{CHAVE}101101001"
    assert evento["tipo_evento"] == "101101"
    assert evento["descricao"] == "Cancelamento de NFS-e"
    assert evento["chave"] == CHAVE
    assert evento["sequencia"] == "1"
    assert evento["data_evento"] == datetime(2026, 12, 6, 9, 0, tzinfo=BRASILIA)
    assert evento["ambiente"] == "1"
    assert evento["versao_aplicativo"] == "EMISSOR FICTICIO 1.0"
    assert evento["autor"] == {"cnpj": "11222333000181", "cpf": None}
    assert evento["detalhes"] == {
        "codigo_motivo": "1",
        "motivo": "SERVICO NAO PRESTADO - CANCELAMENTO FICTICIO",
    }
    assert evento["retorno"] == {
        "id": f"EVT{CHAVE}101101001",
        "sequencia": "1",
        "data_processamento": datetime(2026, 12, 6, 9, 0, 2, tzinfo=BRASILIA),
        "numero_dfe": "900002",
        "ambiente_gerador": "2",
        "versao_aplicativo": "SefinNac_1.0",
    }


def test_numero_dfe_na_tag_antiga(fixture_xml):
    # Registros mais antigos da Sefin trazem o número em `nDFe` em vez de `nDFSe`.
    xml = fixture_xml("eventos/evento_nfse_cancelamento.xml").read_text(encoding="utf-8")
    xml = xml.replace("<nDFSe>900002</nDFSe>", "<nDFe>900002</nDFe>")
    assert extrair(xml)["retorno"]["numero_dfe"] == "900002"


def test_pedido_sem_registro_e_tags_desconhecidas():
    xml = f"""<pedRegEvento xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.00">
      <infPedReg Id="PRE1"><tpAmb>2</tpAmb><CPFAutor>12345678909</CPFAutor>
        <chNFSe>{CHAVE}</chNFSe><nPedRegEvento>2</nPedRegEvento>
        <e105102><xDesc>Cancelamento de NFS-e por Substituicao</xDesc>
          <cMotivo>01</cMotivo><chSubstituta>123</chSubstituta><novaTag>X</novaTag>
        </e105102>
      </infPedReg>
    </pedRegEvento>"""
    evento = extrair(xml)
    assert evento["tipo"] is TipoDocumento.EVENTO_NFSE
    assert evento["tipo_evento"] == "105102"
    assert evento["autor"] == {"cnpj": None, "cpf": "12345678909"}
    assert evento["data_evento"] is None
    assert evento["detalhes"] == {
        "codigo_motivo": "01",
        "chave_substituta": "123",
        "novaTag": "X",  # tags não mapeadas são mantidas
    }
    assert evento["retorno"] is None
