"""Exceções do pacote."""


class ErroExtratorXML(Exception):
    """Base de todas as exceções do pacote."""


class XMLInvalidoError(ErroExtratorXML):
    """O conteúdo não é um XML bem formado ou não pôde ser lido."""
