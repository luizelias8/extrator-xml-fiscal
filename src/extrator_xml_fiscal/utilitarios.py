"""Funções auxiliares para navegar no dicionário gerado pelo leitor."""

from typing import Any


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
