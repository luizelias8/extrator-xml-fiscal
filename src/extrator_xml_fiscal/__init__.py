"""Extrator de dados de XMLs fiscais brasileiros para JSON."""

from typing import Any

from extrator_xml_fiscal.detector import TipoDocumento, detectar_tipo
from extrator_xml_fiscal.erros import (
    ErroExtratorXML,
    TipoNaoSuportadoError,
    ValorInvalidoError,
    XMLInvalidoError,
)
from extrator_xml_fiscal.extratores import obter_extrator
from extrator_xml_fiscal.leitor import FonteXML, ler_xml, obter_bytes
from extrator_xml_fiscal.serializacao import para_json

__all__ = [
    "ErroExtratorXML",
    "TipoDocumento",
    "TipoNaoSuportadoError",
    "ValorInvalidoError",
    "XMLInvalidoError",
    "extrair",
    "extrair_bruto",
    "extrair_json",
]


def extrair(fonte: FonteXML) -> dict[str, Any]:
    """Extrai os dados de um XML fiscal.

    Args:
        fonte: caminho do arquivo, conteúdo em `bytes` ou o XML em texto.

    Returns:
        Dicionário com a chave `tipo` (ex.: `"NFe"`) e os dados do documento.
        Valores monetários, alíquotas e quantidades vêm como `Decimal`; datas,
        como `datetime` ou `date`; códigos e documentos, como texto.

    Raises:
        XMLInvalidoError: se o XML não puder ser lido.
        TipoNaoSuportadoError: se o tipo de documento não for suportado.
        ValorInvalidoError: se um número ou data do XML estiver malformado.
    """
    conteudo = obter_bytes(fonte)

    tipo = detectar_tipo(ler_xml(conteudo))
    extrator = obter_extrator(tipo)

    # O force_list depende do tipo, que só é conhecido após a primeira leitura;
    # por isso o XML é lido de novo (dos mesmos bytes) com as tags do extrator.
    dados = ler_xml(conteudo, force_list=extrator.force_list)

    return {"tipo": tipo, **extrator.extrair(dados)}


def extrair_bruto(fonte: FonteXML) -> dict[str, Any]:
    """Lê um XML fiscal sem normalizar: devolve o dicionário completo do xmltodict.

    Serve para campos que os extratores ainda não cobrem e para documentos sem
    extrator (ex.: NFS-e de padrões municipais). As tags mantêm os nomes do XML,
    os atributos vêm com `@` (ex.: `@versao`) e todos os valores são texto; só os
    prefixos e as declarações de namespace são removidos.

    Returns:
        `{"tipo": TipoDocumento | None, "dados": {...}}`. O tipo é `None` quando
        o documento não é reconhecido, o que aqui não é erro. Para tipos com
        extrator, as tags repetíveis (ex.: `det`) vêm sempre como lista, como
        na extração normal.

    Raises:
        XMLInvalidoError: se o XML não puder ser lido.
    """
    conteudo = obter_bytes(fonte)
    dados = ler_xml(conteudo)
    # No modo bruto, tipo desconhecido ou sem extrator não é erro.
    tipo: TipoDocumento | None = None
    force_list: tuple[str, ...] = ()
    try:
        tipo = detectar_tipo(dados)
        force_list = obter_extrator(tipo).force_list
    except TipoNaoSuportadoError:
        pass
    if force_list:
        dados = ler_xml(conteudo, force_list=force_list)
    return {"tipo": tipo, "dados": dados}


def extrair_json(fonte: FonteXML, indent: int | None = None) -> str:
    """Extrai os dados de um XML fiscal e devolve o JSON correspondente.

    `Decimal` é serializado como texto (`"500.00"`), sem perder precisão, e
    datas no formato ISO 8601. Aceita as mesmas fontes e gera os mesmos erros
    que `extrair`.
    """
    return para_json(extrair(fonte), indent=indent)
