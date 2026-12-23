"""Extrator de NFS-e do Padrão Nacional (Sefin Nacional), leiaute 1.00.

A NFS-e Nacional tem duas partes:

- `infNFSe`: dados gerados pela autorização (número, emitente, valores
  calculados, ISSQN);
- `DPS` (Declaração de Prestação de Serviço): o que o prestador declarou
  (tomador, intermediário, serviço, tributação).

A DPS também é aceita sozinha (raiz `DPS`), antes da autorização: nesse caso
os campos de `infNFSe` ficam nulos, como a NF-e sem protocolo.

As NFS-e dos padrões municipais (ABRASF e outros) não são atendidas.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data, data_hora, decimal, para_decimal
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.extratores.comum import opcional, sem_atributos
from extrator_xml_fiscal.utilitarios import mapear, pegar

# --- Dados da NFS-e (infNFSe) ------------------------------------------------

NFSE = {
    "numero": "nNFSe",
    "numero_dfse": "nDFSe",
    "status": "cStat",
    "data_processamento": data_hora("dhProc"),
    "ambiente_gerador": "ambGer",
    "tipo_emissao": "tpEmis",
    "processo_emissao": "procEmi",
    "versao_aplicativo": "verAplic",
    "local_emissao": "xLocEmi",
    "local_prestacao": "xLocPrestacao",
    "codigo_municipio_incidencia": "cLocIncid",
    "municipio_incidencia": "xLocIncid",
    "descricao_tributacao_nacional": "xTribNac",
    "descricao_tributacao_municipal": "xTribMun",
    "descricao_nbs": "xNBS",
}

EMITENTE = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "inscricao_municipal": "IM",
    "nome": "xNome",
    "nome_fantasia": "xFant",
    "telefone": "fone",
    "email": "email",
}

ENDERECO_EMITENTE = {
    "logradouro": "xLgr",
    "numero": "nro",
    "complemento": "xCpl",
    "bairro": "xBairro",
    "codigo_municipio": "cMun",
    "uf": "UF",
    "cep": "CEP",
}

# Valores calculados na autorização.
VALORES_NFSE = {
    "base_calculo": decimal("vBC"),
    "aliquota_issqn": decimal("pAliqAplic"),
    "valor_issqn": decimal("vISSQN"),
    "total_retencoes": decimal("vTotalRet"),
    "valor_liquido": decimal("vLiq"),
    "calculo_deducao_reducao": decimal("vCalcDR"),
    "tipo_beneficio_municipal": "tpBM",
    "calculo_beneficio_municipal": decimal("vCalcBM"),
    "outras_informacoes": "xOutInf",
}

# --- DPS ---------------------------------------------------------------------

DPS = {
    "ambiente": "tpAmb",
    "emissao": data_hora("dhEmi"),
    "versao_aplicativo": "verAplic",
    "serie": "serie",
    "numero": "nDPS",
    "competencia": data("dCompet"),
    "tipo_emitente": "tpEmit",
    "codigo_municipio_emissao": "cLocEmi",
}

SUBSTITUICAO = {"chave_substituida": "chSubstda", "motivo": "cMotivo", "descricao": "xMotivo"}

# Prestador, tomador e intermediário têm os mesmos campos de identificação.
PESSOA = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nif": "NIF",
    "motivo_sem_nif": "cNaoNIF",
    "caepf": "CAEPF",
    "inscricao_municipal": "IM",
    "nome": "xNome",
    "telefone": "fone",
    "email": "email",
}

ENDERECO_DPS = {"logradouro": "xLgr", "numero": "nro", "complemento": "xCpl", "bairro": "xBairro"}
ENDERECO_NACIONAL = {"codigo_municipio": "cMun", "cep": "CEP"}
ENDERECO_EXTERIOR = {
    "codigo_pais": "cPais",
    "codigo_postal": "cEndPost",
    "cidade": "xCidade",
    "estado": "xEstProvReg",
}

REGIME_TRIBUTARIO = {
    "simples_nacional": "opSimpNac",
    "regime_apuracao_simples": "regApTribSN",
    "regime_especial": "regEspTrib",
}

SERVICO = {
    "codigo_tributacao_nacional": "cTribNac",
    "codigo_tributacao_municipal": "cTribMun",
    "descricao": "xDescServ",
    "codigo_nbs": "cNBS",
    "codigo_interno": "cIntContrib",
}

COMERCIO_EXTERIOR = {
    "modo_prestacao": "mdPrestacao",
    "vinculo": "vincPrest",
    "moeda": "tpMoeda",
    "valor_servico_moeda": decimal("vServMoeda"),
    "apoio_comex_prestador": "mecAFComexP",
    "apoio_comex_tomador": "mecAFComexT",
    "movimentacao_temporaria_bens": "movTempBens",
    "numero_di": "nDI",
    "numero_re": "nRE",
    "compartilhar_mdic": "mdic",
}

OBRA = {"inscricao_imobiliaria": "inscImobFisc", "codigo": "cObra"}

ATIVIDADE_EVENTO = {
    "descricao": "xNome",
    "data_inicio": data("dtIni"),
    "data_fim": data("dtFim"),
    "identificacao": "idAtvEvt",
}

# Endereço da obra e do evento: CEP ou endereço no exterior, sem município.
ENDERECO_OBRA_EVENTO = {"cep": "CEP", **ENDERECO_DPS}

ISSQN = {
    "tributacao": "tribISSQN",
    "retencao": "tpRetISSQN",
    "aliquota": decimal("pAliq"),
    "tipo_imunidade": "tpImunidade",
    "codigo_pais_resultado": "cPaisResult",
}

# Benefício municipal: a redução da base vem em valor ou em percentual.
BENEFICIO_MUNICIPAL = {
    "numero": "nBM",
    "valor_reducao_base": decimal("vRedBCBM"),
    "percentual_reducao_base": decimal("pRedBCBM"),
}

EXIGIBILIDADE_SUSPENSA = {"tipo": "tpSusp", "numero_processo": "nProcesso"}

PIS_COFINS = {
    "cst": "CST",
    "base_calculo": decimal("vBCPisCofins"),
    "aliquota_pis": decimal("pAliqPis"),
    "aliquota_cofins": decimal("pAliqCofins"),
    "valor_pis": decimal("vPis"),
    "valor_cofins": decimal("vCofins"),
    "retencao": "tpRetPisCofins",
}

RETENCOES_FEDERAIS = {
    "contribuicao_previdenciaria": decimal("vRetCP"),
    "irrf": decimal("vRetIRRF"),
    "csll": decimal("vRetCSLL"),
}

TRIBUTOS_APROXIMADOS_VALOR = {
    "federal": decimal("vTotTribFed"),
    "estadual": decimal("vTotTribEst"),
    "municipal": decimal("vTotTribMun"),
}
TRIBUTOS_APROXIMADOS_PERCENTUAL = {
    "federal": decimal("pTotTribFed"),
    "estadual": decimal("pTotTribEst"),
    "municipal": decimal("pTotTribMun"),
}


def _pessoa(dados: Any, *, com_regime: bool = False) -> dict | None:
    """Prestador, tomador ou intermediário da DPS (só o prestador tem regime)."""
    if dados is None:
        return None
    endereco = pegar(dados, "end")
    resultado = {
        **mapear(dados, PESSOA),
        "endereco": None
        if endereco is None
        else {
            **mapear(endereco, ENDERECO_DPS),
            "nacional": opcional(pegar(endereco, "endNac"), ENDERECO_NACIONAL),
            "exterior": opcional(pegar(endereco, "endExt"), ENDERECO_EXTERIOR),
        },
    }
    if com_regime:
        resultado["regime_tributario"] = opcional(pegar(dados, "regTrib"), REGIME_TRIBUTARIO)
    return resultado


def _endereco_obra_evento(endereco: Any) -> dict | None:
    if endereco is None:
        return None
    return {
        **mapear(endereco, ENDERECO_OBRA_EVENTO),
        "exterior": opcional(pegar(endereco, "endExt"), ENDERECO_EXTERIOR),
    }


def _com_endereco(dados: Any, mapa: dict) -> dict | None:
    """Obra ou atividade de evento: campos do mapa mais o endereço (`end`)."""
    if dados is None:
        return None
    return {**mapear(dados, mapa), "endereco": _endereco_obra_evento(pegar(dados, "end"))}


def _pedido(info: Any) -> dict | None:
    numero = pegar(info, "xPed")
    itens = pegar(info, "gItemPed", "xItemPed", padrao=[])
    if numero is None and not itens:
        return None
    return {"numero": numero, "itens": itens}


def _servico(serv: Any) -> dict | None:
    if serv is None:
        return None
    info = pegar(serv, "infoCompl")
    return {
        "codigo_municipio_prestacao": pegar(serv, "locPrest", "cLocPrestacao"),
        "codigo_pais_prestacao": pegar(serv, "locPrest", "cPaisPrestacao"),
        **mapear(pegar(serv, "cServ"), SERVICO),
        "comercio_exterior": opcional(pegar(serv, "comExt"), COMERCIO_EXTERIOR),
        "obra": _com_endereco(pegar(serv, "obra"), OBRA),
        "atividade_evento": _com_endereco(pegar(serv, "atvEvento"), ATIVIDADE_EVENTO),
        "documento_tecnico": pegar(info, "idDocTec"),
        "documento_referencia": pegar(info, "docRef"),
        "pedido": _pedido(info),
        "informacoes_complementares": pegar(info, "xInfComp"),
    }


def _tributos_aproximados(tot_trib: Any) -> dict | None:
    if tot_trib is None:
        return None
    return {
        "valores": opcional(pegar(tot_trib, "vTotTrib"), TRIBUTOS_APROXIMADOS_VALOR),
        "percentuais": opcional(pegar(tot_trib, "pTotTrib"), TRIBUTOS_APROXIMADOS_PERCENTUAL),
        "percentual_simples": decimal("pTotTribSN").ler(pegar(tot_trib, "pTotTribSN")),
        "nao_informados": pegar(tot_trib, "indTotTrib"),
    }


def _issqn(trib_mun: Any) -> dict | None:
    if trib_mun is None:
        return None
    return {
        **mapear(trib_mun, ISSQN),
        "beneficio_municipal": opcional(pegar(trib_mun, "BM"), BENEFICIO_MUNICIPAL),
        "exigibilidade_suspensa": opcional(pegar(trib_mun, "exigSusp"), EXIGIBILIDADE_SUSPENSA),
    }


def _valores_dps(valores: Any) -> dict | None:
    if valores is None:
        return None
    trib = pegar(valores, "trib")
    trib_fed = pegar(trib, "tribFed")
    return {
        "valor_servico": decimal("vServ").ler(pegar(valores, "vServPrest", "vServ")),
        "valor_recebido": decimal("vReceb").ler(pegar(valores, "vServPrest", "vReceb")),
        "desconto_incondicionado": decimal("vDescIncond").ler(
            pegar(valores, "vDescCondIncond", "vDescIncond")
        ),
        "desconto_condicionado": decimal("vDescCond").ler(
            pegar(valores, "vDescCondIncond", "vDescCond")
        ),
        # Deduções e reduções têm várias formas (percentual, valor, documentos).
        "deducoes_reducoes": sem_atributos(pegar(valores, "vDedRed")),
        "issqn": _issqn(pegar(trib, "tribMun")),
        "federais": None
        if trib_fed is None
        else {
            "pis_cofins": opcional(pegar(trib_fed, "piscofins"), PIS_COFINS),
            **mapear(trib_fed, RETENCOES_FEDERAIS),
        },
        "tributos_aproximados": _tributos_aproximados(pegar(trib, "totTrib")),
    }


# --- IBS/CBS (Reforma Tributária) -------------------------------------------

IBS_CBS_DECLARADO = {
    "finalidade": "finNFSe",
    "consumidor_final": "indFinal",
    "codigo_operacao": "cIndOp",
    "tipo_operacao": "tpOper",
    "tipo_ente_governamental": "tpEnteGov",
    "indicador_destinatario": "indDest",
}

# Documento de um reembolso ou repasse: DF-e nacional (pela chave) ou outro
# documento. Só os campos presentes aparecem, com o grupo do XML em `grupo`.
DOCUMENTO_REEMBOLSO = {
    "tipo_chave": "tipoChaveDFe",
    "descricao_tipo_chave": "xTipoChaveDFe",
    "chave": "chaveDFe",
    "codigo_municipio": "cMunDocFiscal",
    "numero": "nDocFiscal",
    "descricao": "xDocFiscal",
    "numero_documento": "nDoc",
    "descricao_documento": "xDoc",
}

FORNECEDOR = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nif": "NIF",
    "motivo_sem_nif": "cNaoNIF",
    "nome": "xNome",
}

REEMBOLSO = {
    "tipo": "tpReeRepRes",
    "descricao_tipo": "xTpReeRepRes",
    "valor": decimal("vlrReeRepRes"),
    "data_emissao": data("dtEmiDoc"),
    "data_competencia": data("dtCompDoc"),
}

_GRUPOS_DOCUMENTO_REEMBOLSO = ("dFeNacional", "docFiscalOutro", "docOutro")


def _reembolso(documentos: dict) -> dict:
    """Um documento de reembolso, repasse ou ressarcimento (gReeRepRes)."""
    grupo = next((g for g in _GRUPOS_DOCUMENTO_REEMBOLSO if g in documentos), None)
    return {
        **mapear(documentos, REEMBOLSO),
        "fornecedor": opcional(pegar(documentos, "fornec"), FORNECEDOR),
        "documento": None
        if grupo is None
        else {
            "grupo": grupo,
            **mapear(documentos[grupo], DOCUMENTO_REEMBOLSO, omitir_ausentes=True),
        },
    }


def _ibs_cbs_declarado(dados: Any) -> dict | None:
    """IBSCBS da DPS: o que o prestador declarou."""
    if dados is None:
        return None
    trib = pegar(dados, "valores", "trib", "gIBSCBS")
    imovel = pegar(dados, "imovel")
    return {
        **mapear(dados, IBS_CBS_DECLARADO),
        "cst": pegar(trib, "CST"),
        "classificacao_tributaria": pegar(trib, "cClassTrib"),
        "destinatario": _pessoa(pegar(dados, "dest")),
        "imovel": None
        if imovel is None
        else {
            "cib": pegar(imovel, "cCIB"),
            "endereco": _endereco_obra_evento(pegar(imovel, "end")),
        },
        "reembolsos": [
            _reembolso(doc)
            for doc in pegar(dados, "valores", "gReeRepRes", "documentos", padrao=[])
        ],
    }


def _esfera_calculada(percentuais: Any, aliquota: str, sufixo: str, valor: Any) -> dict:
    """Uma esfera (UF, município ou CBS): percentuais de `valores` e o valor de `totCIBS`.

    A alíquota é `pIBSUF`/`pIBSMun`/`pCBS`; redução e alíquota efetiva usam o
    sufixo `UF`/`Mun`/`CBS` (ex.: `pRedAliqUF`, `pAliqEfetUF`).
    """
    return {
        "aliquota": para_decimal(pegar(percentuais, aliquota)),
        "percentual_reducao": para_decimal(pegar(percentuais, f"pRedAliq{sufixo}")),
        "aliquota_efetiva": para_decimal(pegar(percentuais, f"pAliqEfet{sufixo}")),
        "valor": para_decimal(valor),
    }


def _compra_governamental(dados: Any) -> dict | None:
    """gTribCompraGov: alíquotas e valores nas compras governamentais."""
    if dados is None:
        return None
    return {
        nome: {
            "aliquota": para_decimal(pegar(dados, f"p{sufixo}")),
            "valor": para_decimal(pegar(dados, f"v{sufixo}")),
        }
        for nome, sufixo in (("ibs_uf", "IBSUF"), ("ibs_municipal", "IBSMun"), ("cbs", "CBS"))
    }


def _ibs_cbs_calculado(dados: Any) -> dict | None:
    """IBSCBS da NFS-e: o que a Sefin Nacional calculou."""
    if dados is None:
        return None
    valores = pegar(dados, "valores")
    totais = pegar(dados, "totCIBS")
    gibs = pegar(totais, "gIBS")
    return {
        "codigo_localidade_incidencia": pegar(dados, "cLocalidadeIncid"),
        "localidade_incidencia": pegar(dados, "xLocalidadeIncid"),
        "percentual_redutor": para_decimal(pegar(dados, "pRedutor")),
        "base_calculo": para_decimal(pegar(valores, "vBC")),
        "valor_reembolsos": para_decimal(pegar(valores, "vCalcReeRepRes")),
        "ibs_uf": _esfera_calculada(
            pegar(valores, "uf"), "pIBSUF", "UF", pegar(gibs, "gIBSUFTot", "vIBSUF")
        ),
        "ibs_municipal": _esfera_calculada(
            pegar(valores, "mun"), "pIBSMun", "Mun", pegar(gibs, "gIBSMunTot", "vIBSMun")
        ),
        "cbs": _esfera_calculada(
            pegar(valores, "fed"), "pCBS", "CBS", pegar(totais, "gCBS", "vCBS")
        ),
        "ibs": para_decimal(pegar(gibs, "vIBSTot")),
        "valor_total_com_ibs_cbs": para_decimal(pegar(totais, "vTotNF")),
        "compra_governamental": _compra_governamental(pegar(totais, "gTribCompraGov")),
    }


def _ibs_cbs(inf_nfse: Any, inf_dps: Any) -> dict | None:
    """Grupos IBSCBS: o declarado na DPS e o calculado pela Sefin Nacional."""
    declarado = _ibs_cbs_declarado(pegar(inf_dps, "IBSCBS"))
    calculado = _ibs_cbs_calculado(pegar(inf_nfse, "IBSCBS"))
    if declarado is None and calculado is None:
        return None
    return {"declarado": declarado, "calculado": calculado}


@registrar
class ExtratorNFSe(Extrator):
    """Extrai NFS-e do Padrão Nacional, autorizada ou só a DPS assinada."""

    tipos = (TipoDocumento.NFSE,)
    force_list = ("xItemPed", "documentos")

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        nfse = pegar(dados, "NFSe")
        inf = pegar(nfse, "infNFSe")
        emit = pegar(inf, "emit")
        dps = pegar(dados, "DPS") if nfse is None else pegar(inf, "DPS")
        inf_dps = pegar(dps, "infDPS")

        return {
            "versao": pegar(nfse, "@versao"),
            "chave": pegar(inf, "@Id", padrao="").removeprefix("NFS") or None,
            **mapear(inf, NFSE),
            "emitente": None
            if emit is None
            else {
                **mapear(emit, EMITENTE),
                "endereco": opcional(pegar(emit, "enderNac"), ENDERECO_EMITENTE),
            },
            "valores": opcional(pegar(inf, "valores"), VALORES_NFSE),
            "outras_informacoes": pegar(inf, "xOutInf"),
            "dps": None
            if inf_dps is None
            else {
                "versao": pegar(dps, "@versao"),
                "id": pegar(inf_dps, "@Id"),
                **mapear(inf_dps, DPS),
                "substituicao": opcional(pegar(inf_dps, "subst"), SUBSTITUICAO),
            },
            "prestador": _pessoa(pegar(inf_dps, "prest"), com_regime=True),
            "tomador": _pessoa(pegar(inf_dps, "toma")),
            "intermediario": _pessoa(pegar(inf_dps, "interm")),
            "servico": _servico(pegar(inf_dps, "serv")),
            "valores_servico": _valores_dps(pegar(inf_dps, "valores")),
            "ibs_cbs": _ibs_cbs(inf, inf_dps),
        }
