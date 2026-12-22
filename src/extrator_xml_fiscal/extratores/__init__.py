"""Extratores de cada tipo de documento fiscal.

Cada extrator concreto se registra ao ser importado; importe aqui os módulos
novos para que fiquem disponíveis em `extrator_xml_fiscal.extrair`.
"""

from extrator_xml_fiscal.extratores import cte, evento, evento_nfse, mdfe, nfe, nfse  # noqa: F401  (registram os extratores)
from extrator_xml_fiscal.extratores.base import Extrator, obter_extrator, registrar

__all__ = ["Extrator", "obter_extrator", "registrar"]
