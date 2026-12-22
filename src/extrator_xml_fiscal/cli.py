"""Interface de linha de comando: `extrator-xml-fiscal`.

Exemplos:

    extrator-xml-fiscal nota.xml                  # JSON na saída padrão
    extrator-xml-fiscal nota.xml --indent 2       # JSON formatado
    extrator-xml-fiscal nota.xml --bruto          # todas as tags do XML, sem normalizar
    extrator-xml-fiscal pasta/                    # um JSON por linha (JSON Lines)
    extrator-xml-fiscal pasta/ -r --saida json/   # um .json por XML, com subpastas
    cat nota.xml | extrator-xml-fiscal -          # XML pela entrada padrão

Os erros de cada arquivo vão para a saída de erros sem interromper o lote.
Códigos de saída: 0 (tudo certo), 1 (algum arquivo falhou), 2 (uso incorreto).
"""

import argparse
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TextIO

from extrator_xml_fiscal import extrair, extrair_bruto
from extrator_xml_fiscal.erros import ErroExtratorXML
from extrator_xml_fiscal.serializacao import para_json

ENTRADA_PADRAO = "-"


@dataclass(frozen=True)
class Entrada:
    """Um XML a processar e o nome relativo do JSON gerado a partir dele."""

    origem: Path | None  # None: entrada padrão
    relativo: Path

    @property
    def nome(self) -> str:
        return "<entrada padrão>" if self.origem is None else str(self.origem)


def _versao() -> str:
    try:
        return version("extrator-xml-fiscal")
    except PackageNotFoundError:  # pragma: no cover - pacote não instalado
        return "desconhecida"


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="extrator-xml-fiscal",
        description=(
            "Extrai dados de XMLs fiscais brasileiros (NF-e, NFC-e, CT-e, MDF-e, "
            "NFS-e e eventos) para JSON."
        ),
        epilog=(
            "Com um único arquivo, imprime um JSON. Com vários arquivos ou uma pasta, "
            "imprime um JSON por linha (JSON Lines), com o caminho do XML na chave "
            "'arquivo', a menos que --saida seja usado."
        ),
    )
    parser.add_argument(
        "caminhos",
        nargs="+",
        metavar="CAMINHO",
        help="arquivo XML, pasta com XMLs ou '-' para ler da entrada padrão",
    )
    parser.add_argument(
        "-o",
        "--saida",
        type=Path,
        metavar="PASTA",
        help="grava um arquivo .json por XML nesta pasta, em vez de imprimir",
    )
    parser.add_argument(
        "-r",
        "--recursivo",
        action="store_true",
        help="inclui os XMLs das subpastas",
    )
    parser.add_argument(
        "--indent",
        type=int,
        metavar="N",
        help="formata o JSON com N espaços (ignorado na saída JSON Lines)",
    )
    parser.add_argument(
        "--bruto",
        action="store_true",
        help=(
            "entrega todas as tags do XML como estão, sem normalizar, no formato "
            '{"tipo": ..., "dados": {...}}; aceita também documentos sem extrator'
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {_versao()}")
    return parser


def _listar_entradas(caminhos: Sequence[str], recursivo: bool) -> Iterator[Entrada | str]:
    """Expande os caminhos em entradas; caminhos inexistentes viram mensagens de erro."""
    for texto in caminhos:
        if texto == ENTRADA_PADRAO:
            yield Entrada(None, Path("entrada-padrao.xml"))
            continue
        caminho = Path(texto)
        if caminho.is_file():
            yield Entrada(caminho, Path(caminho.name))
        elif caminho.is_dir():
            padrao = "**/*" if recursivo else "*"
            arquivos = (
                a for a in caminho.glob(padrao) if a.is_file() and a.suffix.lower() == ".xml"
            )
            for arquivo in sorted(arquivos):
                yield Entrada(arquivo, arquivo.relative_to(caminho))
        else:
            yield f"{texto}: arquivo ou pasta não encontrado"


def _usar_utf8(fluxo: TextIO) -> None:
    """No Windows o console pode não usar UTF-8; o JSON tem acentos."""
    reconfigure = getattr(fluxo, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _criar_parser()
    args = parser.parse_intermixed_args(argv)

    if args.saida is not None and ENTRADA_PADRAO in args.caminhos:
        parser.error("a entrada padrão ('-') não pode ser usada com --saida")

    _usar_utf8(sys.stdout)
    _usar_utf8(sys.stderr)

    entradas = list(_listar_entradas(args.caminhos, args.recursivo))
    # Um único arquivo explícito gera um JSON; qualquer lote sem --saida gera
    # JSON Lines, com o caminho de origem em `arquivo` para identificar cada linha.
    unico = len(entradas) == 1 and len(args.caminhos) == 1 and not Path(args.caminhos[0]).is_dir()
    json_lines = args.saida is None and not unico
    indent = None if json_lines else args.indent

    sucessos = falhas = 0
    for entrada in entradas:
        if isinstance(entrada, str):
            print(f"erro: {entrada}", file=sys.stderr)
            falhas += 1
            continue
        try:
            fonte = sys.stdin.buffer.read() if entrada.origem is None else entrada.origem
            dados = (extrair_bruto if args.bruto else extrair)(fonte)
        except ErroExtratorXML as erro:
            print(f"erro: {entrada.nome}: {erro}", file=sys.stderr)
            falhas += 1
            continue
        except Exception as erro:  # um defeito num arquivo não interrompe o lote
            print(
                f"erro: {entrada.nome}: erro inesperado ({type(erro).__name__}: {erro})",
                file=sys.stderr,
            )
            falhas += 1
            continue

        if json_lines:
            print(para_json({"arquivo": entrada.nome, **dados}))
        elif args.saida is None:
            print(para_json(dados, indent=indent))
        else:
            destino = args.saida / entrada.relativo.with_suffix(".json")
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(
                para_json(dados, indent=indent) + "\n", encoding="utf-8", newline="\n"
            )
        sucessos += 1

    if len(entradas) > 1 or args.saida is not None:
        print(f"{sucessos} processado(s), {falhas} com erro", file=sys.stderr)
    if not entradas:
        print("aviso: nenhum arquivo XML encontrado", file=sys.stderr)
    return 1 if falhas else 0
