"""Mapas e funções compartilhados entre extratores de documentos diferentes."""

from typing import Any

from extrator_xml_fiscal.conversores import Campo, data, decimal, para_decimal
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


RESPONSAVEL_TECNICO = {
    "cnpj": "CNPJ",
    "contato": "xContato",
    "email": "email",
    "telefone": "fone",
    "id_csrt": "idCSRT",
    "hash_csrt": "hashCSRT",
}

FATURA = {
    "numero": "nFat",
    "valor_original": decimal("vOrig"),
    "desconto": decimal("vDesc"),
    "valor_liquido": decimal("vLiq"),
}

DUPLICATA = {"numero": "nDup", "vencimento": data("dVenc"), "valor": decimal("vDup")}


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


def cobranca(dados: Any) -> dict | None:
    """Grupo cobr (NF-e e CT-e): fatura e duplicatas. `dup` deve estar no force_list."""
    if dados is None:
        return None
    return {
        "fatura": opcional(pegar(dados, "fat"), FATURA),
        "duplicatas": [mapear(dup, DUPLICATA) for dup in pegar(dados, "dup", padrao=[])],
    }


def autorizados_xml(inf: Any) -> list[dict]:
    """autXML: pessoas autorizadas a baixar o XML. `autXML` deve estar no force_list."""
    return [mapear(aut, {"cnpj": "CNPJ", "cpf": "CPF"}) for aut in pegar(inf, "autXML", padrao=[])]


def imposto_com_grupo(dados: Any, prefixo: str, campos: dict[str, str | Campo]) -> dict | None:
    """Mapeia impostos cujo conteúdo fica num grupo de escolha (ICMS00, PISAliq...).

    O nome do grupo encontrado vai em `grupo`; só os campos presentes entram.
    """
    nome, grupo = grupo_por_prefixo(dados, prefixo)
    if nome is None:
        return None
    return {"grupo": nome, **mapear(grupo, campos, omitir_ausentes=True)}


# Redução de alíquota (gRed), dentro de gIBSUF, gIBSMun e gCBS.
REDUCAO_ALIQUOTA = {"percentual": decimal("pRedAliq"), "aliquota_efetiva": decimal("pAliqEfet")}


def _esfera_ibs_cbs(dados: Any, sufixo: str) -> dict | None:
    """gIBSUF, gIBSMun ou gCBS: alíquota, valor e a redução, se houver."""
    if dados is None:
        return None
    return {
        "aliquota": para_decimal(pegar(dados, f"p{sufixo}")),
        "valor": para_decimal(pegar(dados, f"v{sufixo}")),
        "reducao": opcional(pegar(dados, "gRed"), REDUCAO_ALIQUOTA),
    }


def _tributacao_regular(dados: Any) -> dict | None:
    """gTribRegular: como o item seria tributado no regime regular."""
    if dados is None:
        return None

    def esfera(sufixo: str) -> dict:
        return {
            "aliquota_efetiva": para_decimal(pegar(dados, f"pAliqEfetReg{sufixo}")),
            "valor": para_decimal(pegar(dados, f"vTribReg{sufixo}")),
        }

    return {
        "cst": pegar(dados, "CSTReg"),
        "classificacao_tributaria": pegar(dados, "cClassTribReg"),
        "ibs_uf": esfera("IBSUF"),
        "ibs_municipal": esfera("IBSMun"),
        "cbs": esfera("CBS"),
    }


def ibs_cbs(dados: Any) -> dict | None:
    """Grupo IBSCBS (Reforma Tributária), presente no item da NF-e e no CT-e."""
    if dados is None:
        return None
    grupo = pegar(dados, "gIBSCBS")
    return {
        "cst": pegar(dados, "CST"),
        "classificacao_tributaria": pegar(dados, "cClassTrib"),
        "base_calculo": para_decimal(pegar(grupo, "vBC")),
        "ibs_uf": _esfera_ibs_cbs(pegar(grupo, "gIBSUF"), "IBSUF"),
        "ibs_municipal": _esfera_ibs_cbs(pegar(grupo, "gIBSMun"), "IBSMun"),
        "ibs": para_decimal(pegar(grupo, "vIBS")),
        "cbs": _esfera_ibs_cbs(pegar(grupo, "gCBS"), "CBS"),
        "tributacao_regular": _tributacao_regular(pegar(grupo, "gTribRegular")),
    }


def sem_atributos(dados: Any) -> dict | None:
    """Conteúdo de um grupo entregue como está no XML, sem os atributos (`@...`).

    Usado para grupos de leiaute muito variável, como os modais do CT-e e do MDF-e.
    """
    if not isinstance(dados, dict):
        return None
    return {k: v for k, v in dados.items() if not k.startswith("@")}
