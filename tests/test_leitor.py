import pytest

from extrator_xml_fiscal.erros import XMLInvalidoError
from extrator_xml_fiscal.leitor import ler_xml

XML_NFE = """<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe>
    <infNFe Id="NFe35261200000000000000550010000000011000000010" versao="4.00">
      <ide><nNF>1</nNF></ide>
      <det nItem="1"><prod><xProd>Produto A</xProd></prod></det>
    </infNFe>
    <Signature xmlns="http://www.w3.org/2000/09/xmldsig#">
      <SignedInfo/>
    </Signature>
  </NFe>
</nfeProc>"""


def test_le_texto_xml():
    dados = ler_xml(XML_NFE)
    assert dados["nfeProc"]["NFe"]["infNFe"]["ide"]["nNF"] == "1"


def test_remove_declaracoes_de_namespace():
    dados = ler_xml(XML_NFE)
    assert "@xmlns" not in dados["nfeProc"]
    assert "@xmlns" not in dados["nfeProc"]["NFe"]["Signature"]
    assert dados["nfeProc"]["@versao"] == "4.00"


def test_remove_prefixos_de_namespace():
    xml = """<ns2:CompNfse xmlns:ns2="http://www.abrasf.org.br/nfse.xsd">
      <ns2:Nfse><ns2:Numero>10</ns2:Numero></ns2:Nfse>
    </ns2:CompNfse>"""
    assert ler_xml(xml) == {"CompNfse": {"Nfse": {"Numero": "10"}}}


def test_le_arquivo_por_caminho_str_e_path(tmp_path):
    arquivo = tmp_path / "nota.xml"
    arquivo.write_text(XML_NFE, encoding="utf-8")
    assert ler_xml(arquivo) == ler_xml(str(arquivo)) == ler_xml(XML_NFE)


def test_le_bytes_com_bom_e_espacos_iniciais():
    conteudo = b"\xef\xbb\xbf\r\n  " + XML_NFE.encode("utf-8")
    assert ler_xml(conteudo) == ler_xml(XML_NFE)


def test_respeita_encoding_declarado():
    xml = '<?xml version="1.0" encoding="ISO-8859-1"?><a>Ação</a>'
    assert ler_xml(xml.encode("latin-1")) == {"a": "Ação"}


@pytest.mark.parametrize(
    "declaracao",
    ['<?xml version="1.0" encoding="UTF-8"?>', "<?xml version='1.0' encoding='utf-8'?>", ""],
)
def test_le_xml_utf8_salvo_em_windows_1252(declaracao):
    xml = f"{declaracao}<a><b>São Paulo – “Ação”</b></a>"
    assert ler_xml(xml.encode("cp1252")) == {"a": {"b": "São Paulo – “Ação”"}}


def test_byte_indefinido_no_windows_1252_usa_latin_1():
    # 0x81 não existe no Windows-1252; o Latin-1 aceita qualquer byte.
    assert ler_xml(b"<a>Pre\xe7o \x81</a>") == {"a": "Preço \x81"}


def test_utf8_valido_nao_e_recodificado():
    xml = '<?xml version="1.0" encoding="UTF-8"?><a>Ação ✓</a>'
    assert ler_xml(xml.encode("utf-8")) == {"a": "Ação ✓"}


def test_force_list_transforma_tag_unica_em_lista():
    sem = ler_xml(XML_NFE)["nfeProc"]["NFe"]["infNFe"]["det"]
    com = ler_xml(XML_NFE, force_list=["det"])["nfeProc"]["NFe"]["infNFe"]["det"]
    assert isinstance(sem, dict)
    assert isinstance(com, list) and com[0]["@nItem"] == "1"


def test_arquivo_inexistente(tmp_path):
    with pytest.raises(XMLInvalidoError, match="Não foi possível ler"):
        ler_xml(tmp_path / "nao_existe.xml")


@pytest.mark.parametrize("conteudo", [b"", b"   ", "<a><b></a>", b"isto nao e xml"])
def test_conteudo_invalido(conteudo):
    with pytest.raises(XMLInvalidoError):
        ler_xml(conteudo)


def test_entidades_sao_bloqueadas():
    xml = '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "boom">]><a>&x;</a>'
    with pytest.raises(XMLInvalidoError):
        ler_xml(xml)
