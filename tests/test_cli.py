import io
import json
import shutil
import subprocess
import sys

import pytest

from extrator_xml_fiscal.cli import main

NFE = "nfe/nfe_autorizada.xml"


@pytest.fixture
def pasta_xmls(tmp_path, fixture_xml):
    """Pasta com 2 XMLs na raiz, 1 numa subpasta, 1 inválido e 1 arquivo que não é XML."""
    pasta = tmp_path / "xmls"
    (pasta / "sub").mkdir(parents=True)
    shutil.copy(fixture_xml(NFE), pasta / "a_nfe.xml")
    shutil.copy(fixture_xml("cte/cte_autorizado.xml"), pasta / "b_cte.XML")
    shutil.copy(fixture_xml("mdfe/mdfe_autorizado.xml"), pasta / "sub" / "mdfe.xml")
    (pasta / "leia-me.txt").write_text("não é XML", encoding="utf-8")
    return pasta


def _linhas_json(texto):
    return [json.loads(linha) for linha in texto.splitlines()]


def test_arquivo_unico_imprime_json(fixture_xml, capsys):
    assert main([str(fixture_xml(NFE))]) == 0
    saida = capsys.readouterr()
    dados = json.loads(saida.out)
    assert dados["tipo"] == "NFe"
    assert "arquivo" not in dados
    assert saida.err == ""


def test_indent(fixture_xml, capsys):
    main([str(fixture_xml(NFE)), "--indent", "2"])
    assert capsys.readouterr().out.startswith('{\n  "tipo": "NFe"')


def test_pasta_gera_json_lines_com_o_arquivo(pasta_xmls, capsys):
    assert main([str(pasta_xmls), "--indent", "2"]) == 0  # indent é ignorado
    saida = capsys.readouterr()
    linhas = _linhas_json(saida.out)
    assert [(linha["arquivo"], linha["tipo"]) for linha in linhas] == [
        (str(pasta_xmls / "a_nfe.xml"), "NFe"),
        (str(pasta_xmls / "b_cte.XML"), "CTe"),  # extensão em maiúsculas também vale
    ]
    assert list(linhas[0])[:2] == ["arquivo", "tipo"]
    assert "2 processado(s), 0 com erro" in saida.err


def test_pasta_recursiva(pasta_xmls, capsys):
    main([str(pasta_xmls), "-r"])
    tipos = [linha["tipo"] for linha in _linhas_json(capsys.readouterr().out)]
    assert tipos == ["NFe", "CTe", "MDFe"]


def test_varios_arquivos_e_opcoes_misturadas(fixture_xml, capsys):
    main([str(fixture_xml(NFE)), "--indent", "2", str(fixture_xml("nfse/nfse_nacional.xml"))])
    tipos = [linha["tipo"] for linha in _linhas_json(capsys.readouterr().out)]
    assert tipos == ["NFe", "NFSe"]


def test_erros_nao_interrompem_o_lote(pasta_xmls, tmp_path, capsys):
    (pasta_xmls / "quebrado.xml").write_text("<nfeProc>", encoding="utf-8")
    (pasta_xmls / "desconhecido.xml").write_text("<outro/>", encoding="utf-8")

    codigo = main([str(pasta_xmls), str(tmp_path / "nao_existe.xml")])

    saida = capsys.readouterr()
    assert codigo == 1
    assert [linha["tipo"] for linha in _linhas_json(saida.out)] == ["NFe", "CTe"]
    assert "quebrado.xml: XML inválido" in saida.err
    assert "desconhecido.xml: Tipo de documento não suportado" in saida.err
    assert "nao_existe.xml: arquivo ou pasta não encontrado" in saida.err
    assert "2 processado(s), 3 com erro" in saida.err


def test_saida_em_pasta(pasta_xmls, tmp_path, capsys):
    destino = tmp_path / "json"
    assert main([str(pasta_xmls), "-r", "--saida", str(destino), "--indent", "2"]) == 0

    gerados = sorted(p.relative_to(destino).as_posix() for p in destino.rglob("*.json"))
    assert gerados == ["a_nfe.json", "b_cte.json", "sub/mdfe.json"]

    conteudo = (destino / "sub" / "mdfe.json").read_bytes()
    assert conteudo.startswith(b'{\n  "tipo": "MDFe"')  # indent vale para arquivos
    assert b"\r\n" not in conteudo
    assert "arquivo" not in json.loads(conteudo)
    saida = capsys.readouterr()
    assert saida.out == ""
    assert "3 processado(s), 0 com erro" in saida.err


def test_entrada_padrao(fixture_xml, monkeypatch, capsys):
    conteudo = fixture_xml(NFE).read_bytes()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(conteudo)))
    assert main(["-"]) == 0
    assert json.loads(capsys.readouterr().out)["tipo"] == "NFe"


def test_entrada_padrao_com_saida_e_erro_de_uso(tmp_path, capsys):
    with pytest.raises(SystemExit) as erro:
        main(["-", "--saida", str(tmp_path)])
    assert erro.value.code == 2
    assert "não pode ser usada com --saida" in capsys.readouterr().err


def test_pasta_vazia(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert "nenhum arquivo XML encontrado" in capsys.readouterr().err


def test_executa_como_modulo(fixture_xml):
    # Garante que `python -m extrator_xml_fiscal` funciona e que a saída é UTF-8.
    resultado = subprocess.run(
        [sys.executable, "-m", "extrator_xml_fiscal", str(fixture_xml(NFE))],
        capture_output=True,
        check=True,
    )
    dados = json.loads(resultado.stdout.decode("utf-8"))
    assert dados["tipo"] == "NFe"


def test_bruto_arquivo_unico(fixture_xml, capsys):
    assert main([str(fixture_xml(NFE)), "--bruto"]) == 0
    dados = json.loads(capsys.readouterr().out)
    assert dados["tipo"] == "NFe"
    assert dados["dados"]["nfeProc"]["NFe"]["infNFe"]["ide"]["nNF"] == "1234"


def test_bruto_aceita_documento_sem_extrator(pasta_xmls, capsys):
    (pasta_xmls / "c_abrasf.xml").write_text(
        "<CompNfse><Nfse><Numero>10</Numero></Nfse></CompNfse>", encoding="utf-8"
    )
    assert main([str(pasta_xmls), "--bruto"]) == 0
    linhas = _linhas_json(capsys.readouterr().out)
    assert [(linha["tipo"], list(linha)) for linha in linhas] == [
        ("NFe", ["arquivo", "tipo", "dados"]),
        ("CTe", ["arquivo", "tipo", "dados"]),
        (None, ["arquivo", "tipo", "dados"]),
    ]
    assert linhas[2]["dados"] == {"CompNfse": {"Nfse": {"Numero": "10"}}}
