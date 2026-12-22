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
    "procEventoNFe": TipoDocumento.EVENTO_NFE,
    "procEventoCTe": TipoDocumento.EVENTO_CTE,
    "eventoCTe": TipoDocumento.EVENTO_CTE,
    "procEventoMDFe": TipoDocumento.EVENTO_MDFE,
    "eventoMDFe": TipoDocumento.EVENTO_MDFE,
}

# NF-e e NFC-e compartilham o mesmo leiaute; só o modelo (ide/mod) as diferencia.
_TIPO_POR_MODELO_NFE: dict[str, TipoDocumento] = {
    "55": TipoDocumento.NFE,
    "65": TipoDocumento.NFCE,
}


def _detectar_nfe(raiz: str, conteudo: Any) -> TipoDocumento:
    nfe = pegar(conteudo, "NFe") if raiz == "nfeProc" else conteudo
    modelo = pegar(nfe, "infNFe", "ide", "mod")
    try:
        return _TIPO_POR_MODELO_NFE[modelo]
    except KeyError:
        raise TipoNaoSuportadoError(f"Modelo de NF-e não suportado: {modelo!r}") from None


def _detectar_evento_sem_proc(conteudo: Any) -> TipoDocumento:
    # O evento de NF-e sem o envelope procEventoNFe tem raiz genérica `evento`.
    # Como os namespaces foram removidos, confirmamos pela chave da NF-e.
    if pegar(conteudo, "infEvento", "chNFe") is not None:
        return TipoDocumento.EVENTO_NFE
    raise TipoNaoSuportadoError("Evento sem chave de NF-e (chNFe) não suportado.")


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
