"""Extrator de NF-e (modelo 55) e NFC-e (modelo 65), leiaute 4.00.

Os nomes de saída são descritivos, em português; a tag de origem de cada campo
está nos mapas abaixo, o que também serve de documentação de/para.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data, data_hora, decimal, para_decimal
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.extratores.comum import (
    ENDERECO,
    RESPONSAVEL_TECNICO,
    autorizados_xml,
    cobranca,
    ibs_cbs,
    imposto_com_grupo,
    opcional,
    participante,
)
from extrator_xml_fiscal.utilitarios import grupo_por_prefixo, mapear, pegar

# --- Identificação (ide) -----------------------------------------------------

IDE = {
    "codigo_uf": "cUF",
    "modelo": "mod",
    "serie": "serie",
    "numero": "nNF",
    "codigo_numerico": "cNF",
    "digito_verificador": "cDV",
    "natureza_operacao": "natOp",
    "emissao": data_hora("dhEmi"),
    "saida_entrada": data_hora("dhSaiEnt"),
    "data_prevista_entrega": data("dPrevEntrega"),
    "tipo_operacao": "tpNF",
    "destino_operacao": "idDest",
    "codigo_municipio_fato_gerador": "cMunFG",
    "codigo_municipio_fato_gerador_ibs": "cMunFGIBS",
    "tipo_impressao": "tpImp",
    "tipo_emissao": "tpEmis",
    "ambiente": "tpAmb",
    "finalidade": "finNFe",
    # Notas de débito e de crédito (Reforma Tributária).
    "tipo_nota_debito": "tpNFDebito",
    "tipo_nota_credito": "tpNFCredito",
    "consumidor_final": "indFinal",
    "presenca_comprador": "indPres",
    "indicador_intermediador": "indIntermed",
    "processo_emissao": "procEmi",
    "versao_processo": "verProc",
    "data_contingencia": data_hora("dhCont"),
    "justificativa_contingencia": "xJust",
}

# Documentos referenciados (ide/NFref). refNFe, refNFeSig e refCTe trazem só a
# chave; refNF (modelo 1/1A), refNFP (produtor rural) e refECF, os campos abaixo.
DOCUMENTO_REFERENCIADO = {
    "codigo_uf": "cUF",
    "ano_mes": "AAMM",
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "inscricao_estadual": "IE",
    "modelo": "mod",
    "serie": "serie",
    "numero": "nNF",
    "numero_ecf": "nECF",
    "numero_coo": "nCOO",
}

# --- Participantes -----------------------------------------------------------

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

# Locais de retirada e de entrega: identificação e endereço no mesmo grupo.
LOCAL = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "inscricao_estadual": "IE",
    "email": "email",
}

# --- Itens -------------------------------------------------------------------

PRODUTO = {
    "codigo": "cProd",
    "ean": "cEAN",
    "codigo_barras": "cBarra",
    "descricao": "xProd",
    "ncm": "NCM",
    "ex_tipi": "EXTIPI",
    "cest": "CEST",
    "indicador_escala_relevante": "indEscala",
    "cnpj_fabricante": "CNPJFab",
    "codigo_beneficio_fiscal": "cBenef",
    "cfop": "CFOP",
    "unidade": "uCom",
    "quantidade": decimal("qCom"),
    "valor_unitario": decimal("vUnCom"),
    "valor_total": decimal("vProd"),
    "ean_tributavel": "cEANTrib",
    "codigo_barras_tributavel": "cBarraTrib",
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
    "numero_fci": "nFCI",
}

# Declaração de importação (prod/DI) e suas adições.
DECLARACAO_IMPORTACAO = {
    "numero": "nDI",
    "data_registro": data("dDI"),
    "local_desembaraco": "xLocDesemb",
    "uf_desembaraco": "UFDesemb",
    "data_desembaraco": data("dDesemb"),
    "via_transporte": "tpViaTransp",
    "valor_afrmm": decimal("vAFRMM"),
    "forma_intermediacao": "tpIntermedio",
    "cnpj_adquirente": "CNPJ",
    "cpf_adquirente": "CPF",
    "uf_adquirente": "UFTerceiro",
    "codigo_exportador": "cExportador",
}

ADICAO = {
    "numero": "nAdicao",
    "sequencia": "nSeqAdic",
    "codigo_fabricante": "cFabricante",
    "desconto": decimal("vDescDI"),
    "numero_drawback": "nDraw",
}

# Exportação: por item (prod/detExport) e da nota (exporta).
EXPORTACAO_INDIRETA = {
    "registro_exportacao": "nRE",
    "chave": "chNFe",
    "quantidade": decimal("qExport"),
}

EXPORTACAO = {
    "uf_saida": "UFSaidaPais",
    "local_exportacao": "xLocExporta",
    "local_despacho": "xLocDespacho",
}

# Crédito presumido (prod/gCred): até quatro por item.
CREDITO_PRESUMIDO = {
    "codigo": "cCredPresumido",
    "percentual": decimal("pCredPresumido"),
    "valor": decimal("vCredPresumido"),
}

# Intermediador da transação (infIntermed), como um marketplace.
INTERMEDIADOR = {"cnpj": "CNPJ", "identificador": "idCadIntTran"}

# Rastreabilidade (prod/rastro): um registro por lote do produto.
RASTRO = {
    "lote": "nLote",
    "quantidade": decimal("qLote"),
    "data_fabricacao": data("dFab"),
    "data_validade": data("dVal"),
    "codigo_agregacao": "cAgreg",
}

# Combustíveis (prod/comb): produto ANP, CIDE, encerrante e origem.
COMBUSTIVEL = {
    "codigo_anp": "cProdANP",
    "descricao_anp": "descANP",
    "percentual_glp": decimal("pGLP"),
    "percentual_gas_natural_nacional": decimal("pGNn"),
    "percentual_gas_natural_importado": decimal("pGNi"),
    "valor_partida": decimal("vPart"),
    "codif": "CODIF",
    "quantidade_temperatura_ambiente": decimal("qTemp"),
    "uf_consumo": "UFCons",
    "percentual_biodiesel": decimal("pBio"),
}

CIDE = {
    "base_calculo_quantidade": decimal("qBCProd"),
    "aliquota": decimal("vAliqProd"),
    "valor": decimal("vCIDE"),
}

ENCERRANTE = {
    "bico": "nBico",
    "bomba": "nBomba",
    "tanque": "nTanque",
    "valor_inicial": decimal("vEncIni"),
    "valor_final": decimal("vEncFin"),
}

ORIGEM_COMBUSTIVEL = {
    "indicador_importacao": "indImport",
    "codigo_uf_origem": "cUFOrig",
    "percentual": decimal("pOrig"),
}

# Partilha do ICMS com a UF de destino (DIFAL), na venda interestadual a
# consumidor final não contribuinte.
DIFAL = {
    "base_calculo": decimal("vBCUFDest"),
    "base_calculo_fcp": decimal("vBCFCPUFDest"),
    "aliquota_fcp": decimal("pFCPUFDest"),
    "aliquota_interna_destino": decimal("pICMSUFDest"),
    "aliquota_interestadual": decimal("pICMSInter"),
    "percentual_partilha": decimal("pICMSInterPart"),
    "valor_fcp": decimal("vFCPUFDest"),
    "valor_icms_destino": decimal("vICMSUFDest"),
    "valor_icms_remetente": decimal("vICMSUFRemet"),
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
    # ICMSST: ICMS-ST devido à UF de destino, no repasse do ST retido.
    "base_calculo_st_destino": decimal("vBCSTDest"),
    "valor_st_destino": decimal("vICMSSTDest"),
    # ICMSPart: partilha entre a UF de origem e a UF do ST.
    "percentual_base_operacao_propria": decimal("pBCOp"),
    "uf_st": "UFST",
    "valor_operacao": decimal("vICMSOp"),
    "percentual_diferimento": decimal("pDif"),
    "valor_diferido": decimal("vICMSDif"),
    "valor_desonerado": decimal("vICMSDeson"),
    "motivo_desoneracao": "motDesICMS",
    "deduz_desoneracao": "indDeduzDeson",
    "reducao_base_calculo_efetiva": decimal("pRedBCEfet"),
    "base_calculo_efetiva": decimal("vBCEfet"),
    "aliquota_efetiva": decimal("pICMSEfet"),
    "valor_efetivo": decimal("vICMSEfet"),
    "aliquota_credito_sn": decimal("pCredSN"),
    "valor_credito_sn": decimal("vCredICMSSN"),
    # ICMS monofásico sobre combustíveis (ICMS02, 15, 53 e 61): próprio, sujeito
    # a retenção, diferido e retido anteriormente.
    "quantidade_base_monofasico": decimal("qBCMono"),
    "aliquota_ad_rem": decimal("adRemICMS"),
    "valor_monofasico": decimal("vICMSMono"),
    "quantidade_base_monofasico_retencao": decimal("qBCMonoReten"),
    "aliquota_ad_rem_retencao": decimal("adRemICMSReten"),
    "valor_monofasico_retencao": decimal("vICMSMonoReten"),
    "reducao_aliquota_ad_rem": decimal("pRedAdRem"),
    "motivo_reducao_ad_rem": "motRedAdRem",
    "valor_monofasico_operacao": decimal("vICMSMonoOp"),
    "valor_monofasico_diferido": decimal("vICMSMonoDif"),
    "quantidade_base_monofasico_retido": decimal("qBCMonoRet"),
    "aliquota_ad_rem_retido": decimal("adRemICMSRet"),
    "valor_monofasico_retido": decimal("vICMSMonoRet"),
}

IPI = {
    "enquadramento": "cEnq",
    "cnpj_produtor": "CNPJProd",
    "selo": "cSelo",
    "quantidade_selo": decimal("qSelo"),
}

DFE_REFERENCIADO = {"chave": "chaveAcesso", "item": "nItem"}

# Imposto Seletivo (IS), da Reforma Tributária. A alíquota é ad valorem (pIS)
# ou específica por unidade (pISEspec, com uTrib e qTrib).
IMPOSTO_SELETIVO = {
    "cst": "CSTIS",
    "classificacao_tributaria": "cClassTribIS",
    "base_calculo": decimal("vBCIS"),
    "aliquota": decimal("pIS"),
    "aliquota_especifica": decimal("pISEspec"),
    "unidade_tributavel": "uTrib",
    "quantidade_tributavel": decimal("qTrib"),
    "valor": decimal("vIS"),
}

# Imposto de importação (II).
II = {
    "base_calculo": decimal("vBC"),
    "despesas_aduaneiras": decimal("vDespAdu"),
    "valor": decimal("vII"),
    "iof": decimal("vIOF"),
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
    # ICMS monofásico sobre combustíveis: próprio, sujeito a retenção e retido.
    "quantidade_base_monofasico": decimal("qBCMono"),
    "icms_monofasico": decimal("vICMSMono"),
    "quantidade_base_monofasico_retencao": decimal("qBCMonoReten"),
    "icms_monofasico_retencao": decimal("vICMSMonoReten"),
    "quantidade_base_monofasico_retido": decimal("qBCMonoRet"),
    "icms_monofasico_retido": decimal("vICMSMonoRet"),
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

RETENCOES = {
    "pis": decimal("vRetPIS"),
    "cofins": decimal("vRetCOFINS"),
    "csll": decimal("vRetCSLL"),
    "base_calculo_irrf": decimal("vBCIRRF"),
    "irrf": decimal("vIRRF"),
    "base_calculo_previdencia": decimal("vBCRetPrev"),
    "previdencia": decimal("vRetPrev"),
}

TOTAIS_IBS_CBS_MONOFASICO = {
    "ibs": decimal("vIBSMono"),
    "cbs": decimal("vCBSMono"),
    "ibs_retencao": decimal("vIBSMonoReten"),
    "cbs_retencao": decimal("vCBSMonoReten"),
    "ibs_retido": decimal("vIBSMonoRet"),
    "cbs_retido": decimal("vCBSMonoRet"),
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

PAGAMENTO = {
    "indicador": "indPag",
    "forma": "tPag",
    "descricao": "xPag",
    "valor": decimal("vPag"),
    "data": data("dPag"),
    "cnpj_pagamento": "CNPJPag",
    "uf_pagamento": "UFPag",
}

CARTAO = {
    "tipo_integracao": "tpIntegra",
    "cnpj_credenciadora": "CNPJ",
    "bandeira": "tBand",
    "autorizacao": "cAut",
    "cnpj_recebedor": "CNPJReceb",
    "terminal_pagamento": "idTermPag",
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


def _ipi(dados: Any) -> dict | None:
    if dados is None:
        return None
    nome, grupo = grupo_por_prefixo(dados, "IPI")
    return {
        **mapear(dados, IPI, omitir_ausentes=True),
        "grupo": nome,
        **mapear(grupo, IPI_GRUPO, omitir_ausentes=True),
    }


def _local(dados: Any) -> dict | None:
    """retirada ou entrega: o endereço vem no próprio grupo, sem subgrupo."""
    if dados is None:
        return None
    return {**mapear(dados, LOCAL), "endereco": mapear(dados, ENDERECO)}


# Processo judicial ou administrativo referenciado (infAdic/procRef).
PROCESSO_REFERENCIADO = {"numero": "nProc", "origem": "indProc", "tipo_ato": "tpAto"}


def _observacoes(dados: Any, tag: str) -> list[dict]:
    """obsCont ou obsFisco: o nome do campo vem no atributo xCampo."""
    return [
        {"campo": pegar(obs, "@xCampo"), "texto": pegar(obs, "xTexto")}
        for obs in pegar(dados, tag, padrao=[])
    ]


def _informacoes_adicionais(dados: Any) -> dict | None:
    if dados is None:
        return None
    return {
        "contribuinte": pegar(dados, "infCpl"),
        "fisco": pegar(dados, "infAdFisco"),
        "observacoes_contribuinte": _observacoes(dados, "obsCont"),
        "observacoes_fisco": _observacoes(dados, "obsFisco"),
        "processos_referenciados": [
            mapear(p, PROCESSO_REFERENCIADO) for p in pegar(dados, "procRef", padrao=[])
        ],
    }


def _documento_referenciado(nf_ref: dict) -> dict:
    grupo, dados = next(iter(nf_ref.items()))
    if isinstance(dados, dict):
        return {"grupo": grupo, **mapear(dados, DOCUMENTO_REFERENCIADO, omitir_ausentes=True)}
    return {"grupo": grupo, "chave": dados}


def _devolucao(dados: Any) -> dict | None:
    """impostoDevol: percentual da mercadoria devolvida e IPI devolvido."""
    if dados is None:
        return None
    return {
        "percentual": para_decimal(pegar(dados, "pDevol")),
        "ipi_devolvido": para_decimal(pegar(dados, "IPI", "vIPIDevol")),
    }


def _combustivel(dados: Any) -> dict | None:
    if dados is None:
        return None
    return {
        **mapear(dados, COMBUSTIVEL),
        "cide": opcional(pegar(dados, "CIDE"), CIDE),
        "encerrante": opcional(pegar(dados, "encerrante"), ENCERRANTE),
        "origens": [mapear(o, ORIGEM_COMBUSTIVEL) for o in pegar(dados, "origComb", padrao=[])],
    }


def _declaracao_importacao(di: dict) -> dict:
    adicoes = [mapear(a, ADICAO) for a in pegar(di, "adi", padrao=[])]
    return {**mapear(di, DECLARACAO_IMPORTACAO), "adicoes": adicoes}


def _exportacao_item(det_export: dict) -> dict:
    return {
        "numero_drawback": pegar(det_export, "nDraw"),
        "exportacao_indireta": opcional(pegar(det_export, "exportInd"), EXPORTACAO_INDIRETA),
    }


def _item(det: dict) -> dict:
    imposto = pegar(det, "imposto")
    prod = pegar(det, "prod")
    return {
        "numero": pegar(det, "@nItem"),
        **mapear(prod, PRODUTO),
        "creditos_presumidos": [
            mapear(c, CREDITO_PRESUMIDO) for c in pegar(prod, "gCred", padrao=[])
        ],
        "declaracoes_importacao": [
            _declaracao_importacao(di) for di in pegar(prod, "DI", padrao=[])
        ],
        "exportacoes": [_exportacao_item(e) for e in pegar(prod, "detExport", padrao=[])],
        "rastreabilidade": [mapear(r, RASTRO) for r in pegar(prod, "rastro", padrao=[])],
        "combustivel": _combustivel(pegar(prod, "comb")),
        "informacoes_adicionais": pegar(det, "infAdProd"),
        "impostos": {
            "tributos_aproximados": para_decimal(pegar(imposto, "vTotTrib")),
            "icms": imposto_com_grupo(pegar(imposto, "ICMS"), "ICMS", ICMS),
            "ipi": _ipi(pegar(imposto, "IPI")),
            "ii": opcional(pegar(imposto, "II"), II),
            "pis": imposto_com_grupo(pegar(imposto, "PIS"), "PIS", PIS),
            "cofins": imposto_com_grupo(pegar(imposto, "COFINS"), "COFINS", COFINS),
            "difal": opcional(pegar(imposto, "ICMSUFDest"), DIFAL),
            "imposto_seletivo": opcional(pegar(imposto, "IS"), IMPOSTO_SELETIVO),
            "ibs_cbs": ibs_cbs(pegar(imposto, "IBSCBS")),
        },
        "devolucao": _devolucao(pegar(det, "impostoDevol")),
        # Documento fiscal eletrônico referenciado no item (Reforma Tributária).
        "documento_referenciado": opcional(pegar(det, "DFeReferenciado"), DFE_REFERENCIADO),
        # Valor total do item, com tributos e descontos (Reforma Tributária).
        "valor_total_item": para_decimal(pegar(det, "vItem")),
    }


def _totais_ibs(gibs: Any) -> dict | None:
    if gibs is None:
        return None
    return {
        "uf": opcional(
            pegar(gibs, "gIBSUF"), {**TOTAIS_IBS_CBS_ESFERA, "valor": decimal("vIBSUF")}
        ),
        "municipal": opcional(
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
        "cbs": opcional(
            pegar(dados, "gCBS"),
            {**TOTAIS_IBS_CBS_ESFERA, "valor": decimal("vCBS"), **TOTAIS_CREDITO_PRESUMIDO},
        ),
        "monofasico": opcional(pegar(dados, "gMono"), TOTAIS_IBS_CBS_MONOFASICO),
        "estorno_credito": opcional(
            pegar(dados, "gEstornoCred"),
            {"ibs": decimal("vIBSEstCred"), "cbs": decimal("vCBSEstCred")},
        ),
    }


def _volume(vol: dict) -> dict:
    lacres = [pegar(lacre, "nLacre") for lacre in pegar(vol, "lacres", padrao=[])]
    return {**mapear(vol, VOLUME), "lacres": lacres}


def _transporte(dados: Any) -> dict | None:
    if dados is None:
        return None
    return {
        "modalidade_frete": pegar(dados, "modFrete"),
        "transportadora": opcional(pegar(dados, "transporta"), TRANSPORTADORA),
        "veiculo": opcional(pegar(dados, "veicTransp"), VEICULO),
        "volumes": [_volume(vol) for vol in pegar(dados, "vol", padrao=[])],
    }


def _pagamento(det_pag: dict) -> dict:
    return {**mapear(det_pag, PAGAMENTO), "cartao": opcional(pegar(det_pag, "card"), CARTAO)}


@registrar
class ExtratorNFe(Extrator):
    """Extrai NF-e e NFC-e, com ou sem o envelope `nfeProc` (protocolo)."""

    tipos = (TipoDocumento.NFE, TipoDocumento.NFCE)
    force_list = (
        "det",
        "vol",
        "dup",
        "detPag",
        "NFref",
        "autXML",
        "obsCont",
        "obsFisco",
        "origComb",
        "lacres",
        "rastro",
        "DI",
        "adi",
        "detExport",
        "procRef",
        "gCred",
    )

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
            "documentos_referenciados": [
                _documento_referenciado(ref) for ref in pegar(inf, "ide", "NFref", padrao=[])
            ],
            "emitente": participante(pegar(inf, "emit"), EMITENTE, "enderEmit"),
            "destinatario": participante(pegar(inf, "dest"), DESTINATARIO, "enderDest"),
            "local_retirada": _local(pegar(inf, "retirada")),
            "local_entrega": _local(pegar(inf, "entrega")),
            # Pessoas autorizadas a baixar o XML na SEFAZ (ex.: o contador).
            "autorizados_xml": autorizados_xml(inf),
            "itens": [_item(det) for det in pegar(inf, "det", padrao=[])],
            "totais": {
                **mapear(pegar(total, "ICMSTot"), TOTAIS_ICMS),
                "imposto_seletivo": para_decimal(pegar(total, "ISTot", "vIS")),
                "ibs_cbs": _totais_ibs_cbs(pegar(total, "IBSCBSTot")),
                # Valor total da nota com IBS, CBS e Imposto Seletivo.
                "valor_total_com_ibs_cbs": para_decimal(pegar(total, "vNFTot")),
                "retencoes": opcional(pegar(total, "retTrib"), RETENCOES),
            },
            "transporte": _transporte(pegar(inf, "transp")),
            "cobranca": cobranca(pegar(inf, "cobr")),
            "pagamentos": [_pagamento(p) for p in pegar(pag, "detPag", padrao=[])],
            "troco": para_decimal(pegar(pag, "vTroco")),
            "intermediador": opcional(pegar(inf, "infIntermed"), INTERMEDIADOR),
            "informacoes_adicionais": _informacoes_adicionais(pegar(inf, "infAdic")),
            "exportacao": opcional(pegar(inf, "exporta"), EXPORTACAO),
            "compra": opcional(
                pegar(inf, "compra"),
                {"nota_empenho": "xNEmp", "pedido": "xPed", "contrato": "xCont"},
            ),
            "responsavel_tecnico": opcional(pegar(inf, "infRespTec"), RESPONSAVEL_TECNICO),
            "qr_code": pegar(supl, "qrCode"),
            "url_consulta": pegar(supl, "urlChave"),
            "protocolo": opcional(pegar(proc, "protNFe", "infProt"), PROTOCOLO),
        }
