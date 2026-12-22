"""Extrator de MDF-e (modelo 58), leiaute 3.00.

O modal rodoviário, o mais comum, é detalhado em `rodoviario`. Os demais
(aéreo, aquaviário e ferroviário) vão em `dados_modal`, como estão no XML.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data_hora, decimal, inteiro
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.extratores.comum import ENDERECO, opcional, sem_atributos
from extrator_xml_fiscal.utilitarios import mapear, pegar

# --- Identificação (ide) -----------------------------------------------------

IDE = {
    "modelo": "mod",
    "serie": "serie",
    "numero": "nMDF",
    "codigo_numerico": "cMDF",
    "digito_verificador": "cDV",
    "emissao": data_hora("dhEmi"),
    "ambiente": "tpAmb",
    "tipo_emitente": "tpEmit",
    "tipo_transportador": "tpTransp",
    "modal": "modal",
    "tipo_emissao": "tpEmis",
    "processo_emissao": "procEmi",
    "versao_processo": "verProc",
    "uf_inicio": "UFIni",
    "uf_fim": "UFFim",
    "inicio_viagem": data_hora("dhIniViagem"),
    "canal_verde": "indCanalVerde",
    "carregamento_posterior": "indCarregaPosterior",
}

MUNICIPIO_CARREGAMENTO = {"codigo_municipio": "cMunCarrega", "municipio": "xMunCarrega"}

# --- Emitente ----------------------------------------------------------------

EMITENTE = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "nome": "xNome",
    "nome_fantasia": "xFant",
    "inscricao_estadual": "IE",
}

# No MDF-e o e-mail do emitente fica dentro de enderEmit.
ENDERECO_EMITENTE = {**ENDERECO, "email": "email"}

# --- Modal rodoviário --------------------------------------------------------

CIOT = {"ciot": "CIOT", "cnpj": "CNPJ", "cpf": "CPF"}

CONTRATANTE = {"nome": "xNome", "cnpj": "CNPJ", "cpf": "CPF", "id_estrangeiro": "idEstrangeiro"}

VALE_PEDAGIO = {
    "cnpj_fornecedor": "CNPJForn",
    "cnpj_pagador": "CNPJPg",
    "cpf_pagador": "CPFPg",
    "numero_compra": "nCompra",
    "valor": decimal("vValePed"),
    "tipo": "tpValePed",
}

# Campos comuns ao veículo de tração e aos reboques.
VEICULO = {
    "codigo_interno": "cInt",
    "placa": "placa",
    "renavam": "RENAVAM",
    "tara": inteiro("tara"),
    "capacidade_kg": inteiro("capKG"),
    "capacidade_m3": inteiro("capM3"),
    "tipo_carroceria": "tpCar",
    "uf": "UF",
}

PROPRIETARIO = {
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "rntrc": "RNTRC",
    "nome": "xNome",
    "inscricao_estadual": "IE",
    "uf": "UF",
    "tipo": "tpProp",
}

CONDUTOR = {"nome": "xNome", "cpf": "CPF"}

# --- Documentos, seguro e totais ---------------------------------------------

CTE_VINCULADO = {
    "chave": "chCTe",
    "segundo_codigo_barras": "SegCodBarra",
    "reentrega": "indReentrega",
}
NFE_VINCULADA = {
    "chave": "chNFe",
    "segundo_codigo_barras": "SegCodBarra",
    "reentrega": "indReentrega",
}
MDFE_VINCULADO = {"chave": "chMDFe", "reentrega": "indReentrega"}

PRODUTO_PREDOMINANTE = {
    "tipo_carga": "tpCarga",
    "descricao": "xProd",
    "gtin": "cEAN",
    "ncm": "NCM",
}

TOTAIS = {
    "quantidade_ctes": inteiro("qCTe"),
    "quantidade_nfes": inteiro("qNFe"),
    "quantidade_mdfes": inteiro("qMDFe"),
    "valor_carga": decimal("vCarga"),
    "unidade": "cUnid",
    "quantidade_carga": decimal("qCarga"),
}

PROTOCOLO = {
    "numero": "nProt",
    "chave": "chMDFe",
    "data_recebimento": data_hora("dhRecbto"),
    "status": "cStat",
    "motivo": "xMotivo",
    "ambiente": "tpAmb",
    "versao_aplicativo": "verAplic",
}


def _veiculo(dados: Any, **extras: str) -> dict:
    return {
        **mapear(dados, {**VEICULO, **extras}),
        "proprietario": opcional(pegar(dados, "prop"), PROPRIETARIO),
    }


def _rodoviario(rodo: Any) -> dict | None:
    if rodo is None:
        return None
    antt = pegar(rodo, "infANTT")
    tracao = pegar(rodo, "veicTracao")
    return {
        "rntrc": pegar(antt, "RNTRC"),
        "ciots": [mapear(c, CIOT) for c in pegar(antt, "infCIOT", padrao=[])],
        "contratantes": [mapear(c, CONTRATANTE) for c in pegar(antt, "infContratante", padrao=[])],
        "vale_pedagio": [
            mapear(d, VALE_PEDAGIO) for d in pegar(antt, "valePed", "disp", padrao=[])
        ],
        "veiculo_tracao": None
        if tracao is None
        else {
            **_veiculo(tracao, tipo_rodado="tpRod"),
            "condutores": [mapear(c, CONDUTOR) for c in pegar(tracao, "condutor", padrao=[])],
        },
        "reboques": [_veiculo(r) for r in pegar(rodo, "veicReboque", padrao=[])],
        "codigo_agendamento_porto": pegar(rodo, "codAgPorto"),
        "lacres": [pegar(lacre, "nLacre") for lacre in pegar(rodo, "lacRodo", padrao=[])],
    }


def _outros_modais(inf_modal: Any) -> dict | None:
    """Aéreo, aquaviário e ferroviário, como estão no XML (o rodoviário é detalhado)."""
    if pegar(inf_modal, "rodo") is not None:
        return None
    return sem_atributos(inf_modal)


def _descarga(municipio: Any) -> dict:
    return {
        "codigo_municipio": pegar(municipio, "cMunDescarga"),
        "municipio": pegar(municipio, "xMunDescarga"),
        "ctes": [mapear(d, CTE_VINCULADO) for d in pegar(municipio, "infCTe", padrao=[])],
        "nfes": [mapear(d, NFE_VINCULADA) for d in pegar(municipio, "infNFe", padrao=[])],
        "mdfes": [mapear(d, MDFE_VINCULADO) for d in pegar(municipio, "infMDFeTransp", padrao=[])],
    }


def _seguro(seg: Any) -> dict:
    return {
        "responsavel": mapear(
            pegar(seg, "infResp"), {"tipo": "respSeg", "cnpj": "CNPJ", "cpf": "CPF"}
        ),
        "seguradora": opcional(pegar(seg, "infSeg"), {"nome": "xSeg", "cnpj": "CNPJ"}),
        "apolice": pegar(seg, "nApol"),
        "averbacoes": pegar(seg, "nAver", padrao=[]),
    }


@registrar
class ExtratorMDFe(Extrator):
    """Extrai MDF-e, com ou sem o envelope de protocolo."""

    tipos = (TipoDocumento.MDFE,)
    force_list = (
        "infMunCarrega",
        "infPercurso",
        "infCIOT",
        "infContratante",
        "disp",
        "condutor",
        "veicReboque",
        "lacRodo",
        "infMunDescarga",
        "infCTe",
        "infNFe",
        "infMDFeTransp",
        "seg",
        "nAver",
        "lacres",
        "autXML",
    )

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        raiz, conteudo = next(iter(dados.items()))
        if raiz == "mdfeProc":
            documento = pegar(conteudo, "MDFe")
            protocolo = pegar(conteudo, "protMDFe", "infProt")
        else:
            documento, protocolo = conteudo, None

        inf = pegar(documento, "infMDFe")
        ide = pegar(inf, "ide")
        emit = pegar(inf, "emit")
        inf_modal = pegar(inf, "infModal")
        inf_adic = pegar(inf, "infAdic")

        return {
            "versao": pegar(inf, "@versao"),
            "chave": pegar(inf, "@Id", padrao="").removeprefix("MDFe") or None,
            **mapear(ide, IDE),
            "municipios_carregamento": [
                mapear(m, MUNICIPIO_CARREGAMENTO) for m in pegar(ide, "infMunCarrega", padrao=[])
            ],
            "percurso": [pegar(p, "UFPer") for p in pegar(ide, "infPercurso", padrao=[])],
            "emitente": None
            if emit is None
            else {
                **mapear(emit, EMITENTE),
                "endereco": opcional(pegar(emit, "enderEmit"), ENDERECO_EMITENTE),
            },
            "rodoviario": _rodoviario(pegar(inf_modal, "rodo")),
            "dados_modal": _outros_modais(inf_modal),
            "descargas": [_descarga(m) for m in pegar(inf, "infDoc", "infMunDescarga", padrao=[])],
            "seguros": [_seguro(s) for s in pegar(inf, "seg", padrao=[])],
            "produto_predominante": opcional(pegar(inf, "prodPred"), PRODUTO_PREDOMINANTE),
            "totais": opcional(pegar(inf, "tot"), TOTAIS),
            "lacres": [pegar(lacre, "nLacre") for lacre in pegar(inf, "lacres", padrao=[])],
            "autorizados_xml": [
                mapear(a, {"cnpj": "CNPJ", "cpf": "CPF"}) for a in pegar(inf, "autXML", padrao=[])
            ],
            "informacoes_adicionais": None
            if inf_adic is None
            else {
                "fisco": pegar(inf_adic, "infAdFisco"),
                "contribuinte": pegar(inf_adic, "infCpl"),
            },
            "qr_code": pegar(documento, "infMDFeSupl", "qrCodMDFe"),
            "protocolo": opcional(protocolo, PROTOCOLO),
        }
