"""Classe base dos extratores e registro tipo de documento -> extrator."""

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.erros import TipoNaoSuportadoError


class Extrator(ABC):
    """Transforma o dicionário bruto de um documento em dados normalizados.

    Para criar um extrator, herde desta classe, defina `tipos` (e, se preciso,
    `force_list`), implemente `extrair` e decore a classe com `@registrar`.
    """

    tipos: ClassVar[tuple[TipoDocumento, ...]] = ()
    """Tipos de documento que este extrator atende."""

    force_list: ClassVar[tuple[str, ...]] = ()
    """Tags que devem sempre virar lista na leitura (ex.: `det` na NF-e)."""

    @abstractmethod
    def extrair(self, dados: dict[str, Any]) -> dict[str, Any]:
        """Recebe o dicionário de `leitor.ler_xml` e devolve os dados extraídos."""


_REGISTRO: dict[TipoDocumento, type[Extrator]] = {}


def registrar[T: type[Extrator]](classe: T) -> T:
    """Decorador que registra o extrator para cada tipo em `classe.tipos`."""
    if not classe.tipos:
        raise ValueError(f"{classe.__name__} não declara nenhum tipo em `tipos`.")
    for tipo in classe.tipos:
        if tipo in _REGISTRO:
            existente = _REGISTRO[tipo].__name__
            raise ValueError(f"O tipo {tipo} já está registrado para {existente}.")
        _REGISTRO[tipo] = classe
    return classe


def obter_extrator(tipo: TipoDocumento) -> Extrator:
    """Devolve uma instância do extrator registrado para `tipo`."""
    try:
        return _REGISTRO[tipo]()
    except KeyError:
        raise TipoNaoSuportadoError(f"Ainda não há extrator para documentos {tipo}.") from None
