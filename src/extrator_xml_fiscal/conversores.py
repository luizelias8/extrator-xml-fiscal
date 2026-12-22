"""Conversão dos textos do XML para tipos Python (Decimal, int, datetime, date).

Os mapas dos extratores indicam a conversão de cada campo ao lado da tag:

    {"numero": "nNF", "valor_total": decimal("vNF"), "emissao": data_hora("dhEmi")}

Campos indicados só pela tag continuam como texto: códigos, CNPJ, CEP etc.
podem ter zeros à esquerda e não devem virar números.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from extrator_xml_fiscal.erros import ValorInvalidoError


def para_decimal(texto: str | None) -> Decimal | None:
    """Converte valores, alíquotas e quantidades (ex.: `"500.00"`).

    >>> para_decimal("1500.10")
    Decimal('1500.10')
    >>> para_decimal(None) is None
    True
    """
    if texto is None:
        return None
    try:
        valor = Decimal(texto.strip())
    except (InvalidOperation, AttributeError):
        raise ValorInvalidoError(f"Número inválido: {texto!r}") from None
    if not valor.is_finite():
        raise ValorInvalidoError(f"Número inválido: {texto!r}")
    return valor


def para_inteiro(texto: str | None) -> int | None:
    """Converte contagens e medidas inteiras (ex.: `qCTe`, tara em kg).

    >>> para_inteiro("8000")
    8000
    """
    if texto is None:
        return None
    try:
        return int(texto.strip())
    except (ValueError, AttributeError):
        raise ValorInvalidoError(f"Número inteiro inválido: {texto!r}") from None


def para_data_hora(texto: str | None) -> datetime | None:
    """Converte data e hora no formato do leiaute (ISO 8601 com fuso horário).

    >>> emissao = para_data_hora("2026-12-01T10:00:00-03:00")
    >>> emissao.date(), emissao.utcoffset()
    (datetime.date(2026, 12, 1), datetime.timedelta(days=-1, seconds=75600))
    """
    if texto is None:
        return None
    try:
        return datetime.fromisoformat(texto.strip())
    except (ValueError, AttributeError):
        raise ValorInvalidoError(f"Data e hora inválida: {texto!r}") from None


def para_data(texto: str | None) -> date | None:
    """Converte datas no formato `AAAA-MM-DD`.

    >>> para_data("2026-12-31")
    datetime.date(2026, 12, 31)
    """
    if texto is None:
        return None
    try:
        return date.fromisoformat(texto.strip())
    except (ValueError, AttributeError):
        raise ValorInvalidoError(f"Data inválida: {texto!r}") from None


@dataclass(frozen=True)
class Campo:
    """Tag do XML acompanhada da função que converte seu texto."""

    tag: str
    conversor: Callable[[str | None], Any]

    def ler(self, texto: str | None) -> Any:
        try:
            return self.conversor(texto)
        except ValorInvalidoError as erro:
            raise ValorInvalidoError(f"<{self.tag}>: {erro}") from erro


def decimal(tag: str) -> Campo:
    return Campo(tag, para_decimal)


def inteiro(tag: str) -> Campo:
    return Campo(tag, para_inteiro)


def data_hora(tag: str) -> Campo:
    return Campo(tag, para_data_hora)


def data(tag: str) -> Campo:
    return Campo(tag, para_data)
