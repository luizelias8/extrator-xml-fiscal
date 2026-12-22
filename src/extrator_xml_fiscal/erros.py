"""Exceções do pacote."""


class ErroExtratorXML(Exception):
    """Base de todas as exceções do pacote."""


class XMLInvalidoError(ErroExtratorXML):
    """O conteúdo não é um XML bem formado ou não pôde ser lido."""


class TipoNaoSuportadoError(ErroExtratorXML):
    """O XML é válido, mas não é um tipo de documento fiscal suportado."""


class ValorInvalidoError(ErroExtratorXML, ValueError):
    """Um campo do XML tem conteúdo incompatível com seu tipo (número, data...)."""
