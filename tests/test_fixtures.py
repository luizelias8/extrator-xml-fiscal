"""Garante que todas as fixtures são XMLs bem formados e com a raiz esperada."""

import pytest

from extrator_xml_fiscal.leitor import ler_xml

RAIZES_ESPERADAS = {
    "nfe/nfe_autorizada.xml": "nfeProc",
    "nfe/nfce_autorizada.xml": "nfeProc",
    "nfe/nfe_sem_protocolo.xml": "NFe",
    "cte/cte_autorizado.xml": "cteProc",
    "cte/cte_os_autorizado.xml": "cteOSProc",
    "mdfe/mdfe_autorizado.xml": "mdfeProc",
    "nfse/nfse_nacional.xml": "NFSe",
    "nfse/dps_nacional.xml": "DPS",
    "eventos/evento_nfe_cancelamento.xml": "procEventoNFe",
    "eventos/evento_nfe_cancelamento_proc_canc.xml": "procCancNFe",
    "eventos/evento_nfe_cancelamento_canc_nfe.xml": "procCancNFe",
    "eventos/evento_nfe_carta_correcao.xml": "procEventoNFe",
    "eventos/evento_nfe_ciencia_operacao.xml": "procEventoNFe",
    "eventos/evento_cte_cancelamento.xml": "procEventoCTe",
    "eventos/evento_mdfe_encerramento.xml": "procEventoMDFe",
    "eventos/evento_nfse_cancelamento.xml": "evento",
    "inutilizacao/inut_nfe_pedido.xml": "inutNFe",
    "inutilizacao/inut_nfe_retorno.xml": "retInutNFe",
}


@pytest.mark.parametrize(("nome", "raiz"), RAIZES_ESPERADAS.items())
def test_fixture_tem_raiz_esperada(fixture_xml, nome, raiz):
    assert list(ler_xml(fixture_xml(nome))) == [raiz]


def test_todas_as_fixtures_estao_mapeadas(fixture_xml):
    pasta = fixture_xml("nfe/nfe_autorizada.xml").parent.parent
    existentes = {p.relative_to(pasta).as_posix() for p in pasta.rglob("*.xml")}
    assert existentes == set(RAIZES_ESPERADAS)
