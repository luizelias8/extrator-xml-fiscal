"""Extrator de CT-e (modelo 57) e CT-e OS (modelo 67), leiaute 4.00.

O CT-e OS (outros serviços: passageiros, valores, bagagem) compartilha a maior
parte do leiaute com o CT-e. As diferenças tratadas aqui:

- o tomador vem direto em `toma`, em vez do indicador `toma3`/`toma4`;
- não há remetente/destinatário/expedidor/recebedor nem carga, e sim
  `infServico`, com a descrição e a quantidade do serviço.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data, data_hora, decimal, para_decimal
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.extratores.comum import (
    RESPONSAVEL_TECNICO,
    autorizados_xml,
    cobranca,
    ibs_cbs,
    imposto_com_grupo,
    opcional,
    participante,
    sem_atributos,
)
from extrator_xml_fiscal.utilitarios import mapear, pegar

# --- Identificação (ide) -----------------------------------------------------

IDE = {
    "codigo_uf": "cUF",
    "modelo": "mod",
    "serie": "serie",
    "numero": "nCT",
    "codigo_numerico": "cCT",
    "digito_verificador": "cDV",
    "cfop": "CFOP",
    "natureza_operacao": "natOp",
    "emissao": data_hora("dhEmi"),
    "tipo_impressao": "tpImp",
    "tipo_emissao": "tpEmis",
    "ambiente": "tpAmb",
    "tipo_cte": "tpCTe",
    "processo_emissao": "procEmi",
    "versao_processo": "verProc",
    "modal": "modal",
    "tipo_servico": "tpServ",
    "retira": "retira",
    "detalhes_retirada": "xDetRetira",
    "indicador_ie_tomador": "indIEToma",
}

MUNICIPIO_ENVIO = {"codigo_municipio": "cMunEnv", "municipio": "xMunEnv", "uf": "UFEnv"}
MUNICIPIO_INICIO = {"codigo_municipio": "cMunIni", "municipio": "xMunIni", "uf": "UFIni"}
MUNICIPIO_FIM = {"codigo_municipio": "cMunFim", "municipio": "xMunFim", "uf": "UFFim"}

# --- Participantes -----------------------------------------------------------

EMITENTE = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "nome_fantasia": "xFant",
    "inscricao_estadual": "IE",
    "inscricao_estadual_st": "IEST",
    "regime_tributario": "CRT",
}

# Remetente, expedidor, recebedor, destinatário e tomador têm os mesmos campos.
PARTICIPANTE = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "nome_fantasia": "xFant",
    "inscricao_estadual": "IE",
    "inscricao_suframa": "ISUF",
    "telefone": "fone",
    "email": "email",
}

# Indicador do tomador (ide/toma3/toma): de quem são os dados de quem paga o frete.
PAPEIS_TOMADOR = {"0": "remetente", "1": "expedidor", "2": "recebedor", "3": "destinatario"}

# --- Valores e impostos ------------------------------------------------------

COMPONENTE = {"nome": "xNome", "valor": decimal("vComp")}

ICMS = {
    "cst": "CST",
    "reducao_base_calculo": decimal("pRedBC"),
    "base_calculo": decimal("vBC"),
    "aliquota": decimal("pICMS"),
    "valor": decimal("vICMS"),
    "base_calculo_st_retido": decimal("vBCSTRet"),
    "aliquota_st_retido": decimal("pICMSSTRet"),
    "valor_st_retido": decimal("vICMSSTRet"),
    "valor_credito": decimal("vCred"),
    "reducao_base_calculo_outra_uf": decimal("pRedBCOutraUF"),
    "base_calculo_outra_uf": decimal("vBCOutraUF"),
    "aliquota_outra_uf": decimal("pICMSOutraUF"),
    "valor_outra_uf": decimal("vICMSOutraUF"),
    "simples_nacional": "indSN",
}

ICMS_UF_FIM = {
    "base_calculo": decimal("vBCUFFim"),
    "aliquota_fcp": decimal("pFCPUFFim"),
    "aliquota_interna": decimal("pICMSUFFim"),
    "aliquota_interestadual": decimal("pICMSInter"),
    "valor_fcp": decimal("vFCPUFFim"),
    "valor_uf_fim": decimal("vICMSUFFim"),
    "valor_uf_inicio": decimal("vICMSUFIni"),
}

# --- Carga, serviço e documentos ---------------------------------------------

QUANTIDADE_CARGA = {"unidade": "cUnid", "tipo_medida": "tpMed", "quantidade": decimal("qCarga")}

NOTA_FISCAL_PAPEL = {
    "modelo": "mod",
    "serie": "serie",
    "numero": "nDoc",
    "emissao": data("dEmi"),
    "cfop": "nCFOP",
    "valor_produtos": decimal("vProd"),
    "valor_total": decimal("vNF"),
}

NFE_TRANSPORTADA = {"chave": "chave", "pin": "PIN", "previsao_entrega": data("dPrev")}

OUTRO_DOCUMENTO = {
    "tipo": "tpDoc",
    "descricao": "descOutros",
    "numero": "nDoc",
    "emissao": data("dEmi"),
    "valor": decimal("vDocFisc"),
}

PROTOCOLO = {
    "numero": "nProt",
    "chave": "chCTe",
    "data_recebimento": data_hora("dhRecbto"),
    "status": "cStat",
    "motivo": "xMotivo",
    "ambiente": "tpAmb",
    "versao_aplicativo": "verAplic",
}


def _tomador(inf: Any) -> dict | None:
    """Resolve os dados do tomador do serviço (quem paga o frete)."""
    ide = pegar(inf, "ide")

    # CT-e OS: o tomador vem completo em infCte/toma.
    if (toma := pegar(inf, "toma")) is not None:
        return {"papel": "tomador", **participante(toma, PARTICIPANTE, "enderToma")}

    # CT-e: toma4 traz os dados de um terceiro ("outros").
    if (toma4 := pegar(ide, "toma4")) is not None:
        return {"papel": "outros", **participante(toma4, PARTICIPANTE, "enderToma")}

    # CT-e: toma3 só indica qual dos participantes é o tomador.
    papel = PAPEIS_TOMADOR.get(pegar(ide, "toma3", "toma"))
    if papel is None:
        return None
    tag, tag_endereco = {
        "remetente": ("rem", "enderReme"),
        "expedidor": ("exped", "enderExped"),
        "recebedor": ("receb", "enderReceb"),
        "destinatario": ("dest", "enderDest"),
    }[papel]
    dados = participante(pegar(inf, tag), PARTICIPANTE, tag_endereco)
    return {"papel": papel, **(dados or {})}


def _valores_prestacao(vprest: Any) -> dict | None:
    if vprest is None:
        return None
    return {
        "valor_total": para_decimal(pegar(vprest, "vTPrest")),
        "valor_receber": para_decimal(pegar(vprest, "vRec")),
        "componentes": [mapear(c, COMPONENTE) for c in pegar(vprest, "Comp", padrao=[])],
    }


def _impostos(imp: Any) -> dict | None:
    if imp is None:
        return None
    return {
        "icms": imposto_com_grupo(pegar(imp, "ICMS"), "ICMS", ICMS),
        "icms_uf_fim": opcional(pegar(imp, "ICMSUFFim"), ICMS_UF_FIM),
        "tributos_aproximados": para_decimal(pegar(imp, "vTotTrib")),
        "informacoes_fisco": pegar(imp, "infAdFisco"),
        "ibs_cbs": ibs_cbs(pegar(imp, "IBSCBS")),
        # Valor total do documento com IBS e CBS (Reforma Tributária).
        "valor_total_com_ibs_cbs": para_decimal(pegar(imp, "vTotDFe")),
    }


def _carga(inf_carga: Any) -> dict | None:
    if inf_carga is None:
        return None
    return {
        "valor": para_decimal(pegar(inf_carga, "vCarga")),
        "produto_predominante": pegar(inf_carga, "proPred"),
        "outras_caracteristicas": pegar(inf_carga, "xOutCat"),
        "valor_averbacao": para_decimal(pegar(inf_carga, "vCargaAverb")),
        "quantidades": [mapear(q, QUANTIDADE_CARGA) for q in pegar(inf_carga, "infQ", padrao=[])],
    }


def _servico(inf_servico: Any) -> dict | None:
    """infServico do CT-e OS."""
    if inf_servico is None:
        return None
    return {
        "descricao": pegar(inf_servico, "xDescServ"),
        # infQ está no force_list (por causa da carga do CT-e), então é lista.
        "quantidade": para_decimal(pegar(inf_servico, "infQ", 0, "qCarga")),
    }


# Prazo de entrega: a data vem em semData, comData ou noPeriodo, e a hora em
# semHora, comHora ou noInter; o tipo (tpPer/tpHor) diz qual foi usado.
PRAZO_DATA = {
    "data_programada": data("dProg"),
    "data_inicial": data("dIni"),
    "data_final": data("dFim"),
}
PRAZO_HORA = {"hora_programada": "hProg", "hora_inicial": "hIni", "hora_final": "hFim"}


def _primeiro_grupo(dados: Any, nomes: tuple[str, ...]) -> Any:
    return next((pegar(dados, nome) for nome in nomes if pegar(dados, nome) is not None), None)


def _prazo_entrega(entrega: Any) -> dict | None:
    if entrega is None:
        return None
    grupo_data = _primeiro_grupo(entrega, ("semData", "comData", "noPeriodo"))
    grupo_hora = _primeiro_grupo(entrega, ("semHora", "comHora", "noInter"))
    return {
        "tipo_data": pegar(grupo_data, "tpPer"),
        **mapear(grupo_data, PRAZO_DATA),
        "tipo_hora": pegar(grupo_hora, "tpHor"),
        **mapear(grupo_hora, PRAZO_HORA),
    }


def _fluxo(fluxo: Any) -> dict | None:
    if fluxo is None:
        return None
    return {
        "origem": pegar(fluxo, "xOrig"),
        "passagens": [pegar(p, "xPass") for p in pegar(fluxo, "pass", padrao=[])],
        "destino": pegar(fluxo, "xDest"),
        "rota": pegar(fluxo, "xRota"),
    }


def _observacoes(compl: Any, tag: str) -> list[dict]:
    return [
        {"campo": pegar(o, "@xCampo"), "texto": pegar(o, "xTexto")}
        for o in pegar(compl, tag, padrao=[])
    ]


def _documentos(inf_doc: Any) -> dict | None:
    if inf_doc is None:
        return None
    return {
        "nfes": [mapear(d, NFE_TRANSPORTADA) for d in pegar(inf_doc, "infNFe", padrao=[])],
        "notas_papel": [mapear(d, NOTA_FISCAL_PAPEL) for d in pegar(inf_doc, "infNF", padrao=[])],
        "outros": [mapear(d, OUTRO_DOCUMENTO) for d in pegar(inf_doc, "infOutros", padrao=[])],
    }


@registrar
class ExtratorCTe(Extrator):
    """Extrai CT-e e CT-e OS, com ou sem o envelope de protocolo."""

    tipos = (TipoDocumento.CTE, TipoDocumento.CTE_OS)
    force_list = (
        "Comp",
        "infQ",
        "infNFe",
        "infNF",
        "infOutros",
        "ObsCont",
        "infCteComp",
        "dup",
        "autXML",
        "ObsFisco",
        "pass",
    )

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        raiz, conteudo = next(iter(dados.items()))
        if raiz in ("cteProc", "cteOSProc"):
            documento = pegar(conteudo, "CTe" if raiz == "cteProc" else "CTeOS")
            protocolo = pegar(conteudo, "protCTe", "infProt")
        else:
            documento, protocolo = conteudo, None

        inf = pegar(documento, "infCte")
        ide = pegar(inf, "ide")
        compl = pegar(inf, "compl")
        norm = pegar(inf, "infCTeNorm")

        return {
            "versao": pegar(inf, "@versao"),
            "chave": pegar(inf, "@Id", padrao="").removeprefix("CTe") or None,
            **mapear(ide, IDE),
            "municipio_envio": mapear(ide, MUNICIPIO_ENVIO),
            "inicio_prestacao": mapear(ide, MUNICIPIO_INICIO),
            "fim_prestacao": mapear(ide, MUNICIPIO_FIM),
            "emitente": participante(pegar(inf, "emit"), EMITENTE, "enderEmit"),
            "tomador": _tomador(inf),
            "remetente": participante(pegar(inf, "rem"), PARTICIPANTE, "enderReme"),
            "expedidor": participante(pegar(inf, "exped"), PARTICIPANTE, "enderExped"),
            "recebedor": participante(pegar(inf, "receb"), PARTICIPANTE, "enderReceb"),
            "destinatario": participante(pegar(inf, "dest"), PARTICIPANTE, "enderDest"),
            "valores": _valores_prestacao(pegar(inf, "vPrest")),
            "impostos": _impostos(pegar(inf, "imp")),
            "carga": _carga(pegar(norm, "infCarga")),
            "servico": _servico(pegar(norm, "infServico")),
            "documentos": _documentos(pegar(norm, "infDoc")),
            # Cada modal (rodo, aereo, aquav, ferrov, duto, rodoOS) tem leiaute próprio.
            "dados_modal": sem_atributos(pegar(norm, "infModal")),
            "cobranca": cobranca(pegar(norm, "cobr")),
            "cte_substituido": opcional(
                pegar(norm, "infCteSub"), {"chave": "chCte", "altera_tomador": "indAlteraToma"}
            ),
            "ctes_complementados": [pegar(c, "chCTe") for c in pegar(inf, "infCteComp", padrao=[])],
            # Complemento (compl).
            "caracteristica_transporte": pegar(compl, "xCaracAd"),
            "caracteristica_servico": pegar(compl, "xCaracSer"),
            "funcionario_emissor": pegar(compl, "xEmi"),
            "fluxo": _fluxo(pegar(compl, "fluxo")),
            "prazo_entrega": _prazo_entrega(pegar(compl, "Entrega")),
            "municipio_origem_calculo": pegar(compl, "origCalc"),
            "municipio_destino_calculo": pegar(compl, "destCalc"),
            "observacoes": pegar(compl, "xObs"),
            "observacoes_contribuinte": _observacoes(compl, "ObsCont"),
            "observacoes_fisco": _observacoes(compl, "ObsFisco"),
            "autorizados_xml": autorizados_xml(inf),
            "responsavel_tecnico": opcional(pegar(inf, "infRespTec"), RESPONSAVEL_TECNICO),
            "qr_code": pegar(documento, "infCTeSupl", "qrCodCTe"),
            "protocolo": opcional(protocolo, PROTOCOLO),
        }
