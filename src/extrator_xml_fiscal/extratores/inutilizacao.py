"""Extrator da inutilização de numeração da NF-e e da NFC-e.

A empresa inutiliza na SEFAZ uma faixa de números que nunca será usada (por
exemplo, depois de uma falha no sistema que pulou a numeração). O XML pode vir
em três formas:

- `inutNFe`: o pedido assinado pela empresa, com a justificativa;
- `retInutNFe`: a resposta da SEFAZ, com o protocolo;
- `procInutNFe`: o pedido e a resposta juntos.

A identificação (CNPJ, modelo, série, faixa) vem do pedido ou, se ele não
estiver no arquivo, da resposta. Sem a resposta, `retorno` é `null`.
"""

from typing import Any

from extrator_xml_fiscal.conversores import data_hora
from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.extratores.base import Extrator, registrar
from extrator_xml_fiscal.utilitarios import mapear, pegar

IDENTIFICACAO = {
    "ambiente": "tpAmb",
    "codigo_uf": "cUF",
    "ano": "ano",
    "cnpj": "CNPJ",
    "cpf": "CPF",
    "modelo": "mod",
    "serie": "serie",
    "numero_inicial": "nNFIni",
    "numero_final": "nNFFin",
}

RETORNO = {
    "id": "@Id",
    "ambiente": "tpAmb",
    "versao_aplicativo": "verAplic",
    "status": "cStat",
    "motivo": "xMotivo",
    "codigo_uf": "cUF",
    "data_recebimento": data_hora("dhRecbto"),
    "protocolo": "nProt",
}


@registrar
class ExtratorInutilizacaoNFe(Extrator):
    """Extrai a inutilização de numeração da NF-e (pedido, resposta ou ambos)."""

    tipos = (TipoDocumento.INUTILIZACAO_NFE,)

    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        raiz, conteudo = next(iter(dados.items()))
        if raiz == "procInutNFe":
            pedido = pegar(conteudo, "inutNFe")
            resposta = pegar(conteudo, "retInutNFe")
        elif raiz == "inutNFe":
            pedido, resposta = conteudo, None
        else:
            pedido, resposta = None, conteudo

        inf_pedido = pegar(pedido, "infInut")
        inf_resposta = pegar(resposta, "infInut")
        identificacao = inf_pedido if inf_pedido is not None else inf_resposta

        return {
            "versao": pegar(conteudo, "@versao"),
            "id": pegar(inf_pedido, "@Id"),
            **mapear(identificacao, IDENTIFICACAO),
            "justificativa": pegar(inf_pedido, "xJust"),
            "retorno": None if inf_resposta is None else mapear(inf_resposta, RETORNO),
        }
