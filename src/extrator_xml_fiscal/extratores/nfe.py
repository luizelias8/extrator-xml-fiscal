"""Extrator de NF-e (modelo 55) e NFC-e (modelo 65), leiaute 4.00.

Os nomes de saída são descritivos, em português; a tag de origem de cada campo
está nos mapas abaixo, o que também serve de documentação de/para.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data, data_hora, decimal, para_decimal
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.utilitarios import grupo_por_prefixo, mapear, pegar

# --- Identificação (ide) -----------------------------------------------------

IDE = {
    "modelo": "mod",
    "serie": "serie",
    "numero": "nNF",
    "codigo_numerico": "cNF",
    "digito_verificador": "cDV",
    "natureza_operacao": "natOp",
    "emissao": data_hora("dhEmi"),
    "saida_entrada": data_hora("dhSaiEnt"),
    "tipo_operacao": "tpNF",
    "destino_operacao": "idDest",
    "codigo_municipio_fato_gerador": "cMunFG",
    "tipo_impressao": "tpImp",
    "tipo_emissao": "tpEmis",
    "ambiente": "tpAmb",
    "finalidade": "finNFe",
    "consumidor_final": "indFinal",
    "presenca_comprador": "indPres",
    "processo_emissao": "procEmi",
    "versao_processo": "verProc",
}

# --- Participantes -----------------------------------------------------------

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

EMITENTE = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "nome_fantasia": "xFant",
    "inscricao_estadual": "IE",
    "inscricao_estadual_st": "IEST",
    "inscricao_municipal": "IM",
    "cnae": "CNAE",
    "regime_tributario": "CRT",
}

DESTINATARIO = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "id_estrangeiro": "idEstrangeiro",
    "nome": "xNome",
    "indicador_ie": "indIEDest",
    "inscricao_estadual": "IE",
    "inscricao_suframa": "ISUF",
    "inscricao_municipal": "IM",
    "email": "email",
}

# --- Itens -------------------------------------------------------------------

PRODUTO = {
    "codigo": "cProd",
    "ean": "cEAN",
    "descricao": "xProd",
    "ncm": "NCM",
    "cest": "CEST",
    "cfop": "CFOP",
    "unidade": "uCom",
    "quantidade": decimal("qCom"),
    "valor_unitario": decimal("vUnCom"),
    "valor_total": decimal("vProd"),
    "ean_tributavel": "cEANTrib",
    "unidade_tributavel": "uTrib",
    "quantidade_tributavel": decimal("qTrib"),
    "valor_unitario_tributavel": decimal("vUnTrib"),
    "frete": decimal("vFrete"),
    "seguro": decimal("vSeg"),
    "desconto": decimal("vDesc"),
    "outras_despesas": decimal("vOutro"),
    "compoe_total": "indTot",
    "pedido": "xPed",
    "item_pedido": "nItemPed",
}

ICMS = {
    "origem": "orig",
    "cst": "CST",
    "csosn": "CSOSN",
    "modalidade_base_calculo": "modBC",
    "reducao_base_calculo": decimal("pRedBC"),
    "base_calculo": decimal("vBC"),
    "aliquota": decimal("pICMS"),
    "valor": decimal("vICMS"),
    "base_calculo_fcp": decimal("vBCFCP"),
    "aliquota_fcp": decimal("pFCP"),
    "valor_fcp": decimal("vFCP"),
    "modalidade_base_calculo_st": "modBCST",
    "mva_st": decimal("pMVAST"),
    "reducao_base_calculo_st": decimal("pRedBCST"),
    "base_calculo_st": decimal("vBCST"),
    "aliquota_st": decimal("pICMSST"),
    "valor_st": decimal("vICMSST"),
    "base_calculo_fcp_st": decimal("vBCFCPST"),
    "aliquota_fcp_st": decimal("pFCPST"),
    "valor_fcp_st": decimal("vFCPST"),
    "base_calculo_st_retido": decimal("vBCSTRet"),
    "aliquota_consumidor_final": decimal("pST"),
    "valor_icms_substituto": decimal("vICMSSubstituto"),
    "valor_st_retido": decimal("vICMSSTRet"),
    "valor_operacao": decimal("vICMSOp"),
    "percentual_diferimento": decimal("pDif"),
    "valor_diferido": decimal("vICMSDif"),
    "valor_desonerado": decimal("vICMSDeson"),
    "motivo_desoneracao": "motDesICMS",
    "aliquota_credito_sn": decimal("pCredSN"),
    "valor_credito_sn": decimal("vCredICMSSN"),
}

IPI = {
    "enquadramento": "cEnq",
    "cnpj_produtor": "CNPJProd",
    "selo": "cSelo",
}

IPI_GRUPO = {
    "cst": "CST",
    "base_calculo": decimal("vBC"),
    "aliquota": decimal("pIPI"),
    "quantidade": decimal("qUnid"),
    "valor_unidade": decimal("vUnid"),
    "valor": decimal("vIPI"),
}

PIS = {
    "cst": "CST",
    "base_calculo": decimal("vBC"),
    "aliquota": decimal("pPIS"),
    "quantidade": decimal("qBCProd"),
    "aliquota_valor": decimal("vAliqProd"),
    "valor": decimal("vPIS"),
}

COFINS = {
    "cst": "CST",
    "base_calculo": decimal("vBC"),
    "aliquota": decimal("pCOFINS"),
    "quantidade": decimal("qBCProd"),
    "aliquota_valor": decimal("vAliqProd"),
    "valor": decimal("vCOFINS"),
}

# --- Totais ------------------------------------------------------------------

TOTAIS_ICMS = {
    "base_calculo_icms": decimal("vBC"),
    "icms": decimal("vICMS"),
    "icms_desonerado": decimal("vICMSDeson"),
    "fcp_uf_destino": decimal("vFCPUFDest"),
    "icms_uf_destino": decimal("vICMSUFDest"),
    "icms_uf_remetente": decimal("vICMSUFRemet"),
    "fcp": decimal("vFCP"),
    "base_calculo_st": decimal("vBCST"),
    "icms_st": decimal("vST"),
    "fcp_st": decimal("vFCPST"),
    "fcp_st_retido": decimal("vFCPSTRet"),
    "produtos": decimal("vProd"),
    "frete": decimal("vFrete"),
    "seguro": decimal("vSeg"),
    "desconto": decimal("vDesc"),
    "ii": decimal("vII"),
    "ipi": decimal("vIPI"),
    "ipi_devolvido": decimal("vIPIDevol"),
    "pis": decimal("vPIS"),
    "cofins": decimal("vCOFINS"),
    "outras_despesas": decimal("vOutro"),
    "valor_total": decimal("vNF"),
    "tributos_aproximados": decimal("vTotTrib"),
}

TOTAIS_IBS_CBS_ESFERA = {
    "diferimento": decimal("vDif"),
    "devolucao_tributos": decimal("vDevTrib"),
}

TOTAIS_CREDITO_PRESUMIDO = {
    "credito_presumido": decimal("vCredPres"),
    "credito_presumido_condicao_suspensiva": decimal("vCredPresCondSus"),
}

# --- Transporte, cobrança, pagamento e protocolo -----------------------------

TRANSPORTADORA = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "inscricao_estadual": "IE",
    "endereco": "xEnder",
    "municipio": "xMun",
    "uf": "UF",
}

VEICULO = {"placa": "placa", "uf": "UF", "rntc": "RNTC"}

VOLUME = {
    "quantidade": decimal("qVol"),
    "especie": "esp",
    "marca": "marca",
    "numeracao": "nVol",
    "peso_liquido": decimal("pesoL"),
    "peso_bruto": decimal("pesoB"),
}

FATURA = {
    "numero": "nFat",
    "valor_original": decimal("vOrig"),
    "desconto": decimal("vDesc"),
    "valor_liquido": decimal("vLiq"),
}

DUPLICATA = {"numero": "nDup", "vencimento": data("dVenc"), "valor": decimal("vDup")}

PAGAMENTO = {
    "indicador": "indPag",
    "forma": "tPag",
    "descricao": "xPag",
    "valor": decimal("vPag"),
    "data": data("dPag"),
}

CARTAO = {
    "tipo_integracao": "tpIntegra",
    "cnpj_credenciadora": "CNPJ",
    "bandeira": "tBand",
    "autorizacao": "cAut",
}

PROTOCOLO = {
    "numero": "nProt",
    "chave": "chNFe",
    "data_recebimento": data_hora("dhRecbto"),
    "status": "cStat",
    "motivo": "xMotivo",
    "ambiente": "tpAmb",
    "versao_aplicativo": "verAplic",
}


def _participante(dados: Any, campos: dict[str, str], tag_endereco: str) -> dict | None:
    if dados is None:
        return None
    return {
        **mapear(dados, campos),
        "endereco": _opcional(pegar(dados, tag_endereco), ENDERECO),
    }


def _opcional(dados: Any, campos: dict[str, str]) -> dict | None:
    """Mapeia um grupo opcional: `None` se o grupo não existir no XML."""
    return None if dados is None else mapear(dados, campos)


def _imposto_com_grupo(dados: Any, prefixo: str, campos: dict[str, str]) -> dict | None:
    """Mapeia impostos cujo conteúdo fica num grupo de escolha (ICMS00, PISAliq...)."""
    nome, grupo = grupo_por_prefixo(dados, prefixo)
    if nome is None:
        return None
    return {"grupo": nome, **mapear(grupo, campos, omitir_ausentes=True)}


def _ipi(dados: Any) -> dict | None:
    if dados is None:
        return None
    nome, grupo = grupo_por_prefixo(dados, "IPI")
    return {
        **mapear(dados, IPI, omitir_ausentes=True),
        "grupo": nome,
        **mapear(grupo, IPI_GRUPO, omitir_ausentes=True),
    }


def _ibs_cbs_item(dados: Any) -> dict | None:
    """Grupo IBSCBS do item (Reforma Tributária, NT 2025.002)."""
    if dados is None:
        return None
    grupo = pegar(dados, "gIBSCBS")
    return {
        "cst": pegar(dados, "CST"),
        "classificacao_tributaria": pegar(dados, "cClassTrib"),
        "base_calculo": para_decimal(pegar(grupo, "vBC")),
        "ibs_uf": _opcional(
            pegar(grupo, "gIBSUF"), {"aliquota": decimal("pIBSUF"), "valor": decimal("vIBSUF")}
        ),
        "ibs_municipal": _opcional(
            pegar(grupo, "gIBSMun"), {"aliquota": decimal("pIBSMun"), "valor": decimal("vIBSMun")}
        ),
        "ibs": para_decimal(pegar(grupo, "vIBS")),
        "cbs": _opcional(
            pegar(grupo, "gCBS"), {"aliquota": decimal("pCBS"), "valor": decimal("vCBS")}
        ),
    }


def _item(det: dict) -> dict:
    imposto = pegar(det, "imposto")
    return {
        "numero": pegar(det, "@nItem"),
        **mapear(pegar(det, "prod"), PRODUTO),
        "informacoes_adicionais": pegar(det, "infAdProd"),
        "impostos": {
            "tributos_aproximados": para_decimal(pegar(imposto, "vTotTrib")),
            "icms": _imposto_com_grupo(pegar(imposto, "ICMS"), "ICMS", ICMS),
            "ipi": _ipi(pegar(imposto, "IPI")),
            "pis": _imposto_com_grupo(pegar(imposto, "PIS"), "PIS", PIS),
            "cofins": _imposto_com_grupo(pegar(imposto, "COFINS"), "COFINS", COFINS),
            "ibs_cbs": _ibs_cbs_item(pegar(imposto, "IBSCBS")),
        },
    }


def _totais_ibs(gibs: Any) -> dict | None:
    if gibs is None:
        return None
    return {
        "uf": _opcional(
            pegar(gibs, "gIBSUF"), {**TOTAIS_IBS_CBS_ESFERA, "valor": decimal("vIBSUF")}
        ),
        "municipal": _opcional(
            pegar(gibs, "gIBSMun"), {**TOTAIS_IBS_CBS_ESFERA, "valor": decimal("vIBSMun")}
        ),
        "valor": para_decimal(pegar(gibs, "vIBS")),
        **mapear(gibs, TOTAIS_CREDITO_PRESUMIDO),
    }


def _totais_ibs_cbs(dados: Any) -> dict | None:
    """Grupo IBSCBSTot dos totais (Reforma Tributária, NT 2025.002)."""
    if dados is None:
        return None
    return {
        "base_calculo": para_decimal(pegar(dados, "vBCIBSCBS")),
        "ibs": _totais_ibs(pegar(dados, "gIBS")),
        "cbs": _opcional(
            pegar(dados, "gCBS"),
            {**TOTAIS_IBS_CBS_ESFERA, "valor": decimal("vCBS"), **TOTAIS_CREDITO_PRESUMIDO},
        ),
    }


def _transporte(dados: Any) -> dict | None:
    if dados is None:
        return None
    return {
        "modalidade_frete": pegar(dados, "modFrete"),
        "transportadora": _opcional(pegar(dados, "transporta"), TRANSPORTADORA),
        "veiculo": _opcional(pegar(dados, "veicTransp"), VEICULO),
        "volumes": [mapear(vol, VOLUME) for vol in pegar(dados, "vol", padrao=[])],
    }


def _cobranca(dados: Any) -> dict | None:
    if dados is None:
        return None
    return {
        "fatura": _opcional(pegar(dados, "fat"), FATURA),
        "duplicatas": [mapear(dup, DUPLICATA) for dup in pegar(dados, "dup", padrao=[])],
    }


def _pagamento(det_pag: dict) -> dict:
    return {**mapear(det_pag, PAGAMENTO), "cartao": _opcional(pegar(det_pag, "card"), CARTAO)}


@registrar
class ExtratorNFe(Extrator):
    """Extrai NF-e e NFC-e, com ou sem o envelope `nfeProc` (protocolo)."""

    tipos = (TipoDocumento.NFE, TipoDocumento.NFCE)
    force_list = ("det", "vol", "dup", "detPag", "NFref", "autXML", "obsCont", "obsFisco")

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        proc = pegar(dados, "nfeProc")
        nfe = pegar(proc, "NFe") if proc is not None else pegar(dados, "NFe")
        inf = pegar(nfe, "infNFe")
        total = pegar(inf, "total")
        pag = pegar(inf, "pag")
        supl = pegar(nfe, "infNFeSupl")

        return {
            "versao": pegar(inf, "@versao"),
            "chave": pegar(inf, "@Id", padrao="").removeprefix("NFe") or None,
            **mapear(pegar(inf, "ide"), IDE),
            "emitente": _participante(pegar(inf, "emit"), EMITENTE, "enderEmit"),
            "destinatario": _participante(pegar(inf, "dest"), DESTINATARIO, "enderDest"),
            "itens": [_item(det) for det in pegar(inf, "det", padrao=[])],
            "totais": {
                **mapear(pegar(total, "ICMSTot"), TOTAIS_ICMS),
                "ibs_cbs": _totais_ibs_cbs(pegar(total, "IBSCBSTot")),
            },
            "transporte": _transporte(pegar(inf, "transp")),
            "cobranca": _cobranca(pegar(inf, "cobr")),
            "pagamentos": [_pagamento(p) for p in pegar(pag, "detPag", padrao=[])],
            "troco": para_decimal(pegar(pag, "vTroco")),
            "informacoes_adicionais": _opcional(
                pegar(inf, "infAdic"), {"contribuinte": "infCpl", "fisco": "infAdFisco"}
            ),
            "qr_code": pegar(supl, "qrCode"),
            "url_consulta": pegar(supl, "urlChave"),
            "protocolo": _opcional(pegar(proc, "protNFe", "infProt"), PROTOCOLO),
        }
