"""Extratores de cada tipo de documento fiscal.

Cada extrator concreto se registra ao ser importado; importe aqui os módulos
novos para que fiquem disponíveis em `extrator_xml_fiscal.extrair`.
"""

from extrator_xml_fiscal.extratores import (  # noqa: F401  (registram os extratores)
    cte,
    evento,
    evento_nfse,
    inutilizacao,
    mdfe,
    nfe,
    nfse,
)
from extrator_xml_fiscal.extratores.base import Extrator, obter_extrator, registrar

__all__ = ["Extrator", "obter_extrator", "registrar"]
