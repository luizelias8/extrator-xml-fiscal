"""Identificação do tipo de documento fiscal a partir do dicionário lido."""

from enum import StrEnum
from typing import Any

from extrator_xml_fiscal.erros import TipoNaoSuportadoError
from extrator_xml_fiscal.utilitarios import pegar


class TipoDocumento(StrEnum):
    """Tipos de documento reconhecidos pelo pacote."""

    NFE = "NFe"
    NFCE = "NFCe"
    CTE = "CTe"
    CTE_OS = "CTeOS"
    MDFE = "MDFe"
    NFSE = "NFSe"
    EVENTO_NFE = "EventoNFe"
    EVENTO_CTE = "EventoCTe"
    EVENTO_MDFE = "EventoMDFe"
    EVENTO_NFSE = "EventoNFSe"
    INUTILIZACAO_NFE = "InutilizacaoNFe"


# Raízes cujo tipo não depende do conteúdo. Cada documento pode vir
# "processado" (com protocolo, ex.: cteProc) ou só assinado (ex.: CTe).
_TIPO_POR_RAIZ: dict[str, TipoDocumento] = {
    "cteProc": TipoDocumento.CTE,
    "CTe": TipoDocumento.CTE,
    "cteOSProc": TipoDocumento.CTE_OS,
    "CTeOS": TipoDocumento.CTE_OS,
    "mdfeProc": TipoDocumento.MDFE,
    "MDFe": TipoDocumento.MDFE,
    "NFSe": TipoDocumento.NFSE,
    # DPS assinada, antes da autorização da NFS-e Nacional.
    "DPS": TipoDocumento.NFSE,
    "procEventoNFe": TipoDocumento.EVENTO_NFE,
    # Cancelamento de NF-e no envelope de alguns sistemas: lote enviado + resposta.
    "procCancNFe": TipoDocumento.EVENTO_NFE,
    "procEventoCTe": TipoDocumento.EVENTO_CTE,
    "eventoCTe": TipoDocumento.EVENTO_CTE,
    "procEventoMDFe": TipoDocumento.EVENTO_MDFE,
    "eventoMDFe": TipoDocumento.EVENTO_MDFE,
    # Pedido de registro de evento da NFS-e Nacional, antes do processamento.
    "pedRegEvento": TipoDocumento.EVENTO_NFSE,
    # Inutilização de numeração: pedido, resposta da SEFAZ ou os dois juntos.
    "inutNFe": TipoDocumento.INUTILIZACAO_NFE,
    "retInutNFe": TipoDocumento.INUTILIZACAO_NFE,
    "procInutNFe": TipoDocumento.INUTILIZACAO_NFE,
}

# NF-e e NFC-e compartilham o mesmo leiaute; só o modelo (ide/mod) as diferencia.
_TIPO_POR_MODELO_NFE: dict[str, TipoDocumento] = {
    "55": TipoDocumento.NFE,
    "65": TipoDocumento.NFCE,
}


def _detectar_nfe(raiz: str, conteudo: Any) -> TipoDocumento:
    nfe = pegar(conteudo, "NFe") if raiz == "nfeProc" else conteudo
    if pegar(nfe, "infNFe") is None:
        # A NFS-e da Prefeitura de São Paulo, por exemplo, também usa a raiz <NFe>.
        raise TipoNaoSuportadoError(
            f"XML com raiz <{raiz}> sem infNFe: não é uma NF-e. Pode ser uma NFS-e"
            " municipal, como a de São Paulo, que usa o mesmo nome de raiz."
        )
    modelo = pegar(nfe, "infNFe", "ide", "mod")
    try:
        return _TIPO_POR_MODELO_NFE[modelo]
    except KeyError:
        raise TipoNaoSuportadoError(f"Modelo de NF-e não suportado: {modelo!r}") from None


def _detectar_evento_sem_proc(conteudo: Any) -> TipoDocumento:
    # A raiz genérica `evento` é usada pelo evento de NF-e sem o envelope
    # procEventoNFe e pelo evento da NFS-e Nacional. Como os namespaces foram
    # removidos, a diferença está no conteúdo de infEvento.
    if pegar(conteudo, "infEvento", "chNFe") is not None:
        return TipoDocumento.EVENTO_NFE
    if pegar(conteudo, "infEvento", "pedRegEvento") is not None:
        return TipoDocumento.EVENTO_NFSE
    raise TipoNaoSuportadoError(
        "Evento não reconhecido: sem chave de NF-e (chNFe) nem pedido da NFS-e (pedRegEvento)."
    )


def detectar_tipo(dados: dict[str, Any]) -> TipoDocumento:
    """Identifica o tipo do documento fiscal.

    Args:
        dados: dicionário devolvido por `leitor.ler_xml`.

    Raises:
        TipoNaoSuportadoError: se a raiz ou o modelo não forem reconhecidos.
    """
    if not isinstance(dados, dict) or len(dados) != 1:
        raise TipoNaoSuportadoError("Esperado um dicionário com uma única raiz.")

    raiz, conteudo = next(iter(dados.items()))

    if raiz in ("nfeProc", "NFe"):
        return _detectar_nfe(raiz, conteudo)
    if raiz == "evento":
        return _detectar_evento_sem_proc(conteudo)
    try:
        return _TIPO_POR_RAIZ[raiz]
    except KeyError:
        raise TipoNaoSuportadoError(f"Tipo de documento não suportado: raiz <{raiz}>") from None
