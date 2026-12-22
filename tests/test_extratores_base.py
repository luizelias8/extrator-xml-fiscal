import pytest

from extrator_xml_fiscal.detector import TipoDocumento
from extrator_xml_fiscal.erros import TipoNaoSuportadoError
from extrator_xml_fiscal.extratores import Extrator, base, obter_extrator, registrar


@pytest.fixture(autouse=True)
def registro_vazio(monkeypatch):
    """Isola cada teste com um registro vazio, sem afetar os extratores reais."""
    monkeypatch.setattr(base, "_REGISTRO", {})


def test_registrar_e_obter_extrator():
    @registrar
    class ExtratorCTe(Extrator):
        tipos = (TipoDocumento.CTE, TipoDocumento.CTE_OS)

        def extrair(self, dados):
            return {}

    assert isinstance(obter_extrator(TipoDocumento.CTE), ExtratorCTe)
    assert isinstance(obter_extrator(TipoDocumento.CTE_OS), ExtratorCTe)


def test_obter_extrator_nao_registrado():
    with pytest.raises(TipoNaoSuportadoError, match="Ainda não há extrator para documentos MDFe"):
        obter_extrator(TipoDocumento.MDFE)


def test_registrar_tipo_duplicado():
    @registrar
    class Primeiro(Extrator):
        tipos = (TipoDocumento.NFE,)

        def extrair(self, dados):
            return {}

    with pytest.raises(ValueError, match="já está registrado para Primeiro"):

        @registrar
        class Segundo(Extrator):
            tipos = (TipoDocumento.NFE,)

            def extrair(self, dados):
                return {}


def test_registrar_sem_tipos():
    with pytest.raises(ValueError, match="não declara nenhum tipo"):

        @registrar
        class SemTipo(Extrator):
            def extrair(self, dados):
                return {}


def test_extrator_sem_extrair_nao_instancia():
    class Incompleto(Extrator):
        tipos = (TipoDocumento.NFE,)

    with pytest.raises(TypeError):
        Incompleto()
