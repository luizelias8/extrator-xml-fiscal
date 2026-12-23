"""Leitura de XMLs fiscais para dicionários Python.

Este é o único módulo do pacote que conhece o xmltodict: o restante trabalha
apenas com o dicionário devolvido por `ler_xml`.
"""

import re
from collections.abc import Iterable
from os import PathLike
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError

import xmltodict

from extrator_xml_fiscal.erros import XMLInvalidoError

type FonteXML = str | bytes | PathLike[str]

_BOM_UTF8 = b"\xef\xbb\xbf"
_ENCODING_DECLARADO = re.compile(rb"""^<\?xml[^>]*?encoding\s*=\s*["']([^"']+)["']""")


class _SemNamespace(dict):
    """Mapeamento que descarta qualquer namespace.

    Com `process_namespaces=True`, o xmltodict consulta este mapeamento para
    abreviar cada namespace; devolver `None` faz a tag ficar sem prefixo.
    Assim, `<nfe:infNFe>` e `<infNFe xmlns="...">` viram simplesmente `infNFe`.
    """

    def __missing__(self, chave: str) -> None:
        return None


def _remover_xmlns(caminho: list, chave: str, valor: Any) -> tuple[str, Any] | None:
    """Descarta os atributos de declaração de namespace (`@xmlns`, `@xmlns:x`)."""
    if chave == "@xmlns" or chave.startswith("@xmlns:"):
        return None
    return chave, valor


def obter_bytes(fonte: FonteXML) -> bytes:
    """Converte a fonte (caminho, bytes ou texto XML) em bytes.

    Útil para ler o arquivo do disco uma única vez e parseá-lo mais de uma vez.

    Raises:
        XMLInvalidoError: se a fonte for um caminho e o arquivo não puder ser lido.
    """
    if isinstance(fonte, bytes):
        return fonte
    if isinstance(fonte, str) and fonte.lstrip("\ufeff \t\r\n").startswith("<"):
        return fonte.encode("utf-8")

    caminho = Path(fonte)
    try:
        return caminho.read_bytes()
    except OSError as erro:
        raise XMLInvalidoError(f"Não foi possível ler o arquivo {caminho}: {erro}") from erro


def _limpar_inicio(conteudo: bytes) -> bytes:
    """Remove BOM e espaços antes da declaração XML.

    Ambos aparecem com frequência em XMLs exportados por sistemas emissores e
    fazem o expat falhar ("XML or text declaration not at start of entity").
    """
    conteudo = conteudo.lstrip()
    if conteudo.startswith(_BOM_UTF8):
        conteudo = conteudo[len(_BOM_UTF8) :].lstrip()
    return conteudo


def _corrigir_codificacao(conteudo: bytes) -> bytes:
    """Recodifica para UTF-8 o XML que diz ser UTF-8 mas foi salvo em Windows-1252.

    Acontece quando outro programa regrava o arquivo: a declaração continua
    dizendo UTF-8 (ou não diz nada, e o padrão é UTF-8), mas os acentos ficam
    em Windows-1252/Latin-1, e o expat rejeita o XML ("invalid token"). Só
    entra em ação quando os bytes não são UTF-8 válido; XMLs com outra
    codificação declarada (ex.: ISO-8859-1) são lidos normalmente pelo expat.
    """
    declarado = _ENCODING_DECLARADO.match(conteudo)
    if declarado and declarado.group(1).lower() not in (b"utf-8", b"utf8"):
        return conteudo
    try:
        conteudo.decode("utf-8")
    except UnicodeDecodeError:
        try:
            texto = conteudo.decode("cp1252")
        except UnicodeDecodeError:
            # Bytes que o Windows-1252 não define: Latin-1 aceita qualquer byte.
            texto = conteudo.decode("latin-1")
        return texto.encode("utf-8")
    return conteudo


def ler_xml(fonte: FonteXML, force_list: Iterable[str] = ()) -> dict[str, Any]:
    """Lê um XML e devolve seu conteúdo como dicionário, sem namespaces.

    Args:
        fonte: caminho do arquivo (`str` ou `Path`), conteúdo em `bytes` ou o
            próprio XML em `str` (detectado por começar com `<`).
        force_list: nomes de tags que devem sempre virar lista, mesmo quando
            aparecem uma única vez (ex.: `det`, os itens da NF-e).

    Returns:
        Dicionário no formato do xmltodict: atributos com prefixo `@` e texto
        de tags com atributos em `#text`.

    Um XML que declara UTF-8 mas foi salvo em Windows-1252 (comum quando outro
    programa regrava o arquivo) é recodificado antes da leitura.

    Raises:
        XMLInvalidoError: se o arquivo não puder ser lido ou o XML for inválido.
    """
    conteudo = _corrigir_codificacao(_limpar_inicio(obter_bytes(fonte)))
    if not conteudo:
        raise XMLInvalidoError("O conteúdo do XML está vazio.")

    try:
        return xmltodict.parse(
            conteudo,
            process_namespaces=True,
            namespaces=_SemNamespace(),
            force_list=tuple(force_list) or None,
            postprocessor=_remover_xmlns,
        )
    except (ExpatError, ValueError) as erro:
        raise XMLInvalidoError(f"XML inválido: {erro}") from erro
