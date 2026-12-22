"""Extrator de dados de XMLs fiscais brasileiros para JSON."""

from typing import Any

from extrator_xml_fiscal.detector import TipoDocumento, detectar_tipo
from extrator_xml_fiscal.erros import ErroExtratorXML, TipoNaoSuportadoError, XMLInvalidoError
from extrator_xml_fiscal.extratores import obter_extrator
from extrator_xml_fiscal.leitor import FonteXML, ler_xml, obter_bytes

__all__ = [
    "ErroExtratorXML",
    "TipoDocumento",
    "TipoNaoSuportadoError",
    "XMLInvalidoError",
    "extrair",
]


def extrair(fonte: FonteXML) -> dict[str, Any]:
    """Extrai os dados de um XML fiscal.

    Args:
        fonte: caminho do arquivo, conteúdo em `bytes` ou o XML em texto.

    Returns:
        Dicionário com a chave `tipo` (ex.: `"NFe"`) e os dados do documento.

    Raises:
        XMLInvalidoError: se o XML não puder ser lido.
        TipoNaoSuportadoError: se o tipo de documento não for suportado.
    """
    conteudo = obter_bytes(fonte)

    tipo = detectar_tipo(ler_xml(conteudo))
    extrator = obter_extrator(tipo)

    # O force_list depende do tipo, que só é conhecido após a primeira leitura;
    # por isso o XML é lido de novo (dos mesmos bytes) com as tags do extrator.
    dados = ler_xml(conteudo, force_list=extrator.force_list)

    return {"tipo": tipo, **extrator.extrair(dados)}


def main() -> None:
    print("Hello from extrator-xml-fiscal!")
