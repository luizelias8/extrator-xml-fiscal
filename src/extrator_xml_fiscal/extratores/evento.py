"""Extrator de eventos de NF-e, CT-e e MDF-e.

Os três documentos usam a mesma estrutura de evento, mudando só os nomes do
envelope e da chave:

    procEventoNFe  / evento      / infEvento (chNFe)  + retEvento
    procEventoCTe  / eventoCTe   / infEvento (chCTe)  + retEventoCTe
    procEventoMDFe / eventoMDFe  / infEvento (chMDFe) + retEventoMDFe

Alguns sistemas guardam o cancelamento de NF-e num envelope próprio, que junta
o lote enviado com a resposta da SEFAZ. Há duas variantes:

    procCancNFe / envEvento / evento + retEnvEvento / retEvento
    procCancNFe / cancNFe / procEventoNFe + retCancNFe / retEnvEvento / retEvento

Os detalhes (`detEvento`) variam conforme o tipo do evento. No CT-e e no MDF-e
eles ficam dentro de um grupo específico (ex.: `evCancCTe`), que é desembrulhado.
Tags conhecidas são renomeadas; as demais são mantidas com o nome original,
para que nenhuma informação de eventos menos comuns seja perdida.
"""

from dataclasses import dataclass
from typing import Any

from extrator_xml_fiscal.conversores import Campo, data, data_hora
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.erros import TipoNaoSuportadoError
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.utilitarios import mapear, pegar


@dataclass(frozen=True)
class _Familia:
    """Nomes que mudam de um documento para outro."""

    proc: str
    evento: str
    retorno: str
    chave: str
    descricoes: dict[str, str]


# Descrições por extenso; códigos ausentes usam o `descEvento` do próprio XML.
_DESCRICOES_NFE = {
    "110110": "Carta de Correção",
    "110111": "Cancelamento",
    "110112": "Cancelamento por Substituição",
    "110140": "EPEC",
    "210200": "Confirmação da Operação",
    "210210": "Ciência da Operação",
    "210220": "Desconhecimento da Operação",
    "210240": "Operação não Realizada",
}

_DESCRICOES_CTE = {
    "110110": "Carta de Correção",
    "110111": "Cancelamento",
    "110113": "EPEC",
    "110160": "Registro Multimodal",
    "110180": "Comprovante de Entrega",
    "110181": "Cancelamento do Comprovante de Entrega",
    "610110": "Prestação do Serviço em Desacordo",
}

_DESCRICOES_MDFE = {
    "110111": "Cancelamento",
    "110112": "Encerramento",
    "110114": "Inclusão de Condutor",
    "110115": "Inclusão de DF-e",
}

_FAMILIAS = {
    TipoDocumento.EVENTO_NFE: _Familia(
        "procEventoNFe", "evento", "retEvento", "chNFe", _DESCRICOES_NFE
    ),
    TipoDocumento.EVENTO_CTE: _Familia(
        "procEventoCTe", "eventoCTe", "retEventoCTe", "chCTe", _DESCRICOES_CTE
    ),
    TipoDocumento.EVENTO_MDFE: _Familia(
        "procEventoMDFe", "eventoMDFe", "retEventoMDFe", "chMDFe", _DESCRICOES_MDFE
    ),
}

AUTOR = {"cnpj": "CNPJ", "cpf": "CPF"}

RETORNO = {
    "status": "cStat",
    "motivo": "xMotivo",
    "protocolo": "nProt",
    "data_registro": data_hora("dhRegEvento"),
    "descricao": "xEvento",
    "orgao": "cOrgao",
    "ambiente": "tpAmb",
    "versao_aplicativo": "verAplic",
    "cnpj_destinatario": "CNPJDest",
    "cpf_destinatario": "CPFDest",
    "email_destinatario": "emailDest",
}

# Tags de detEvento com nome conhecido. `descEvento` vai para o topo.
DETALHES: dict[str, str] = {
    "nProt": "protocolo_autorizacao",
    "xJust": "justificativa",
    "xCorrecao": "correcao",
    "xCondUso": "condicoes_uso",
    "chNFeRef": "chave_substituta",
    "cOrgaoAutor": "orgao_autor",
    "tpAutor": "tipo_autor",
    "verAplic": "versao_aplicativo",
    "cUF": "uf",
    "cMun": "codigo_municipio",
}
_DETALHES_CONVERTIDOS: dict[str, tuple[str, Campo]] = {
    "dtEnc": ("data_encerramento", data("dtEnc")),
    "dhEntrega": ("data_entrega", data_hora("dhEntrega")),
}

CONDUTOR = {"nome": "xNome", "cpf": "CPF"}

CORRECAO_CTE = {
    "grupo": "grupoAlterado",
    "campo": "campoAlterado",
    "valor": "valorAlterado",
    "item": "nroItemAlterado",
}


def _desembrulhar(det_evento: Any) -> Any:
    """No CT-e/MDF-e, os detalhes ficam num único grupo `ev...` dentro de detEvento."""
    if isinstance(det_evento, dict):
        filhos = {k: v for k, v in det_evento.items() if not k.startswith("@")}
        if len(filhos) == 1:
            nome, conteudo = next(iter(filhos.items()))
            if nome.startswith("ev") and isinstance(conteudo, dict):
                return conteudo
    return det_evento


def _detalhes(det_evento: Any) -> dict[str, Any]:
    conteudo = _desembrulhar(det_evento)
    if not isinstance(conteudo, dict):
        return {}

    detalhes: dict[str, Any] = {}
    for tag, valor in conteudo.items():
        if tag.startswith("@") or tag == "descEvento":
            continue
        if tag in DETALHES:
            detalhes[DETALHES[tag]] = valor
        elif tag in _DETALHES_CONVERTIDOS:
            nome, campo = _DETALHES_CONVERTIDOS[tag]
            detalhes[nome] = campo.ler(valor)
        elif tag == "condutor":
            detalhes["condutor"] = mapear(valor, CONDUTOR)
        elif tag == "infCorrecao":
            detalhes["correcoes"] = [mapear(c, CORRECAO_CTE) for c in valor]
        else:
            detalhes[tag] = valor
    return detalhes


def _proc_canc(conteudo: Any) -> tuple[Any, Any]:
    """Evento e retorno do envelope procCancNFe, nas suas duas variantes."""
    if pegar(conteudo, "envEvento") is not None:
        evento = pegar(conteudo, "envEvento", "evento")
        retorno = pegar(conteudo, "retEnvEvento", "retEvento", "infEvento")
    else:
        proc = pegar(conteudo, "cancNFe", "procEventoNFe")
        evento = pegar(proc, "evento")
        retorno = pegar(proc, "retEvento", "infEvento")
        if retorno is None:
            retorno = pegar(conteudo, "retCancNFe", "retEnvEvento", "retEvento", "infEvento")
    if evento is None:
        raise TipoNaoSuportadoError(
            "Envelope procCancNFe não reconhecido: sem envEvento nem cancNFe/procEventoNFe."
        )
    return evento, retorno


def _descricao(familia: _Familia, tipo_evento: Any, det_evento: Any) -> Any:
    if tipo_evento in familia.descricoes:
        return familia.descricoes[tipo_evento]
    return pegar(_desembrulhar(det_evento), "descEvento")


@registrar
class ExtratorEvento(Extrator):
    """Extrai eventos de NF-e, CT-e e MDF-e, com ou sem o envelope procEvento."""

    tipos = tuple(_FAMILIAS)
    force_list = ("infCorrecao",)

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        raiz, conteudo = next(iter(dados.items()))
        if raiz == "procCancNFe":
            familia = _FAMILIAS[TipoDocumento.EVENTO_NFE]
            return self._evento(familia, *_proc_canc(conteudo))

        familia = next(f for f in _FAMILIAS.values() if raiz in (f.proc, f.evento))
        if raiz == familia.proc:
            evento = pegar(conteudo, familia.evento)
            retorno = pegar(conteudo, familia.retorno, "infEvento")
        else:
            evento, retorno = conteudo, None
        return self._evento(familia, evento, retorno)

    @staticmethod
    def _evento(familia: _Familia, evento: Any, retorno: Any) -> dict[str, Any]:
        inf = pegar(evento, "infEvento")
        tipo_evento = pegar(inf, "tpEvento")
        det_evento = pegar(inf, "detEvento")

        return {
            "versao": pegar(evento, "@versao"),
            "id": pegar(inf, "@Id"),
            "tipo_evento": tipo_evento,
            "descricao": _descricao(familia, tipo_evento, det_evento),
            "chave": pegar(inf, familia.chave),
            "sequencia": pegar(inf, "nSeqEvento"),
            "versao_evento": pegar(inf, "verEvento"),
            "data_evento": data_hora("dhEvento").ler(pegar(inf, "dhEvento")),
            "orgao": pegar(inf, "cOrgao"),
            "ambiente": pegar(inf, "tpAmb"),
            "autor": mapear(inf, AUTOR),
            "detalhes": _detalhes(det_evento),
            "retorno": None if retorno is None else mapear(retorno, RETORNO),
        }
