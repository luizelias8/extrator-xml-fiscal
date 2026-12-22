"""Extrator de eventos da NFS-e do Padrão Nacional.

A estrutura é diferente da dos eventos de NF-e, CT-e e MDF-e: o pedido feito
pelo autor (`pedRegEvento/infPedReg`) fica dentro do registro gerado pela
Sefin Nacional (`infEvento`):

    evento / infEvento (dhProc, nDFSe...) / pedRegEvento / infPedReg (chNFSe...)

O pedido também pode vir sozinho, com raiz `pedRegEvento`; nesse caso não há
`retorno`. Os detalhes ficam num grupo cujo nome é o código do evento com o
prefixo `e` (ex.: `e101101`, cancelamento), e a descrição vem em `xDesc`.

A saída segue o formato dos demais eventos (ver `evento.py`).
"""

from typing import Any

from extrator_xml_fiscal.conversores import data_hora
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.utilitarios import mapear, pegar

AUTOR = {"cnpj": "CNPJAutor", "cpf": "CPFAutor"}

# Dados do registro do evento na Sefin Nacional (infEvento).
RETORNO = {
    "id": "@Id",
    "sequencia": "nSeqEvento",
    "data_processamento": data_hora("dhProc"),
    # O número do documento vem em `nDFSe`; registros mais antigos usam `nDFe`.
    "numero_dfe": "nDFSe",
    "ambiente_gerador": "ambGer",
    "versao_aplicativo": "verAplic",
}

# Tags dos detalhes com nome conhecido; as demais ficam com o nome original.
DETALHES = {
    "cMotivo": "codigo_motivo",
    "xMotivo": "motivo",
    "chSubstituta": "chave_substituta",
}


def _grupo_do_evento(inf_ped_reg: Any) -> tuple[str | None, Any]:
    """Encontra o grupo `e<código>` e devolve (código, conteúdo)."""
    if isinstance(inf_ped_reg, dict):
        for tag, valor in inf_ped_reg.items():
            if len(tag) == 7 and tag.startswith("e") and tag[1:].isdigit():
                return tag[1:], valor
    return None, None


def _detalhes(grupo: Any) -> dict[str, Any]:
    if not isinstance(grupo, dict):
        return {}
    return {
        DETALHES.get(tag, tag): valor
        for tag, valor in grupo.items()
        if not tag.startswith("@") and tag != "xDesc"
    }


def _retorno(registro: Any) -> dict[str, Any] | None:
    if registro is None:
        return None
    retorno = mapear(registro, RETORNO)
    if retorno["numero_dfe"] is None:
        retorno["numero_dfe"] = pegar(registro, "nDFe")
    return retorno


@registrar
class ExtratorEventoNFSe(Extrator):
    """Extrai eventos da NFS-e Nacional, com ou sem o registro da Sefin."""

    tipos = (TipoDocumento.EVENTO_NFSE,)

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        raiz, conteudo = next(iter(dados.items()))
        if raiz == "evento":
            registro = pegar(conteudo, "infEvento")
            pedido = pegar(registro, "pedRegEvento")
        else:
            registro, pedido = None, conteudo

        inf = pegar(pedido, "infPedReg")
        tipo_evento, grupo = _grupo_do_evento(inf)

        return {
            "versao": pegar(conteudo, "@versao"),
            "id": pegar(inf, "@Id"),
            "tipo_evento": tipo_evento,
            "descricao": pegar(grupo, "xDesc"),
            "chave": pegar(inf, "chNFSe"),
            "sequencia": pegar(inf, "nPedRegEvento"),
            "data_evento": data_hora("dhEvento").ler(pegar(inf, "dhEvento")),
            "ambiente": pegar(inf, "tpAmb"),
            # Aplicativo de quem enviou o pedido; o da Sefin fica em `retorno`.
            "versao_aplicativo": pegar(inf, "verAplic"),
            "autor": mapear(inf, AUTOR),
            "detalhes": _detalhes(grupo),
            "retorno": _retorno(registro),
        }
