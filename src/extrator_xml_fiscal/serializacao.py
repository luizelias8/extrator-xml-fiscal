"""Serialização dos dados extraídos em JSON."""

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any


class CodificadorJSON(json.JSONEncoder):
    """Encoder que entende os tipos produzidos pelos extratores.

    - `Decimal` vira texto (`"500.00"`), preservando a precisão e as casas
      decimais; como número JSON ele seria convertido em float pelo leitor.
    - `datetime` e `date` viram texto ISO 8601 (`"2026-12-01T10:00:00-03:00"`).
    """

    def default(self, o: Any) -> Any:
        if isinstance(o, Decimal):
            return str(o)
        if isinstance(o, datetime | date):
            return o.isoformat()
        return super().default(o)


def para_json(dados: Any, indent: int | None = None) -> str:
    """Serializa os dados extraídos em JSON (UTF-8, sem escapar acentos).

    >>> from decimal import Decimal
    >>> para_json({"valor": Decimal("10.50")})
    '{"valor": "10.50"}'
    """
    return json.dumps(dados, cls=CodificadorJSON, ensure_ascii=False, indent=indent)
