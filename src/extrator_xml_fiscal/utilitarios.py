"""Funções auxiliares para navegar no dicionário gerado pelo leitor."""

from collections.abc import Mapping
from typing import Any

from extrator_xml_fiscal.conversores import Campo


def pegar(dados: Any, *caminho: str | int, padrao: Any = None) -> Any:
    """Percorre `dados` seguindo `caminho` e devolve `padrao` se algo faltar.

    Evita cadeias de `dados["a"]["b"]["c"]` que quebram com `KeyError` quando
    uma tag opcional não existe no XML.

    >>> pegar({"ide": {"nNF": "1"}}, "ide", "nNF")
    '1'
    >>> pegar({"det": [{"nItem": "1"}]}, "det", 0, "nItem")
    '1'
    >>> pegar({"ide": {}}, "ide", "serie", padrao="0")
    '0'
    """
    atual = dados
    for passo in caminho:
        if isinstance(passo, int) and isinstance(atual, list):
            if not -len(atual) <= passo < len(atual):
                return padrao
            atual = atual[passo]
        elif isinstance(passo, str) and isinstance(atual, dict):
            if passo not in atual:
                return padrao
            atual = atual[passo]
        else:
            return padrao
    return padrao if atual is None else atual


def mapear(
    origem: Any, campos: Mapping[str, str | Campo], *, omitir_ausentes: bool = False
) -> dict[str, Any]:
    """Monta um dicionário renomeando tags do XML para nomes de saída.

    Args:
        origem: dicionário de onde os valores são lidos.
        campos: mapa `nome_de_saida -> tag_do_xml`; a tag pode vir num `Campo`
            (ex.: `decimal("vNF")`) para converter o texto.
        omitir_ausentes: se verdadeiro, campos ausentes não entram no resultado;
            caso contrário, entram com `None` (esquema estável).

    >>> mapear({"nNF": "1"}, {"numero": "nNF", "serie": "serie"})
    {'numero': '1', 'serie': None}
    >>> mapear({"nNF": "1"}, {"numero": "nNF", "serie": "serie"}, omitir_ausentes=True)
    {'numero': '1'}
    """
    resultado = {}
    for nome, tag in campos.items():
        if isinstance(tag, Campo):
            valor = tag.ler(pegar(origem, tag.tag))
        else:
            valor = pegar(origem, tag)
        if valor is None and omitir_ausentes:
            continue
        resultado[nome] = valor
    return resultado


def grupo_por_prefixo(dados: Any, prefixo: str) -> tuple[str | None, Any]:
    """Encontra o primeiro filho cujo nome começa com `prefixo`.

    Útil para grupos de escolha do leiaute, em que só um entre vários existe,
    como `ICMS00`, `ICMS20` ou `ICMSSN102` dentro de `<ICMS>`.

    >>> grupo_por_prefixo({"cEnq": "999", "IPINT": {"CST": "53"}}, "IPI")
    ('IPINT', {'CST': '53'})
    >>> grupo_por_prefixo({}, "ICMS")
    (None, None)
    """
    if isinstance(dados, dict):
        for nome, valor in dados.items():
            if nome.startswith(prefixo):
                return nome, valor
    return None, None
