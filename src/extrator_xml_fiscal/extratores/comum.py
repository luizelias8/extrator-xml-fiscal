"""Mapas e funções compartilhados entre extratores de documentos diferentes."""

from typing import Any

from extrator_xml_fiscal.conversores import Campo, decimal, para_decimal
from extrator_xml_fiscal.utilitarios import grupo_por_prefixo, mapear, pegar

ENDERECO = {
    "logradouro": "xLgr",
    "numero": "nro",
    "complemento": "xCpl",
    "bairro": "xBairro",
    "codigo_municipio": "cMun",
    "municipio": "xMun",
    "uf": "UF",
    "cep": "CEP",
    "codigo_pais": "cPais",
    "pais": "xPais",
    "telefone": "fone",
}


def opcional(dados: Any, campos: dict[str, str | Campo]) -> dict | None:
    """Mapeia um grupo opcional: `None` se o grupo não existir no XML."""
    return None if dados is None else mapear(dados, campos)


def participante(dados: Any, campos: dict[str, str | Campo], tag_endereco: str) -> dict | None:
    """Mapeia emitente, destinatário etc., incluindo o endereço em `tag_endereco`."""
    if dados is None:
        return None
    return {
        **mapear(dados, campos),
        "endereco": opcional(pegar(dados, tag_endereco), ENDERECO),
    }


def imposto_com_grupo(dados: Any, prefixo: str, campos: dict[str, str | Campo]) -> dict | None:
    """Mapeia impostos cujo conteúdo fica num grupo de escolha (ICMS00, PISAliq...).

    O nome do grupo encontrado vai em `grupo`; só os campos presentes entram.
    """
    nome, grupo = grupo_por_prefixo(dados, prefixo)
    if nome is None:
        return None
    return {"grupo": nome, **mapear(grupo, campos, omitir_ausentes=True)}


def ibs_cbs(dados: Any) -> dict | None:
    """Grupo IBSCBS (Reforma Tributária), presente no item da NF-e e no CT-e."""
    if dados is None:
        return None
    grupo = pegar(dados, "gIBSCBS")
    return {
        "cst": pegar(dados, "CST"),
        "classificacao_tributaria": pegar(dados, "cClassTrib"),
        "base_calculo": para_decimal(pegar(grupo, "vBC")),
        "ibs_uf": opcional(
            pegar(grupo, "gIBSUF"), {"aliquota": decimal("pIBSUF"), "valor": decimal("vIBSUF")}
        ),
        "ibs_municipal": opcional(
            pegar(grupo, "gIBSMun"), {"aliquota": decimal("pIBSMun"), "valor": decimal("vIBSMun")}
        ),
        "ibs": para_decimal(pegar(grupo, "vIBS")),
        "cbs": opcional(
            pegar(grupo, "gCBS"), {"aliquota": decimal("pCBS"), "valor": decimal("vCBS")}
        ),
    }


def sem_atributos(dados: Any) -> dict | None:
    """Conteúdo de um grupo entregue como está no XML, sem os atributos (`@...`).

    Usado para grupos de leiaute muito variável, como os modais do CT-e e do MDF-e.
    """
    if not isinstance(dados, dict):
        return None
    return {k: v for k, v in dados.items() if not k.startswith("@")}
