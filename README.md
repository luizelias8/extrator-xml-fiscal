# extrator-xml-fiscal

[![CI](https://github.com/luizelias8/extrator-xml-fiscal/actions/workflows/ci.yml/badge.svg)](https://github.com/luizelias8/extrator-xml-fiscal/actions/workflows/ci.yml)

Pacote Python que lê XMLs fiscais brasileiros (NF-e, NFC-e, CT-e, MDF-e, NFS-e
e eventos) e devolve os dados em JSON, com nomes de campos em português e
valores já convertidos.

```bash
$ extrator-xml-fiscal nota.xml --indent 2
{
  "tipo": "NFe",
  "chave": "35261211222333000181550010000012341123456784",
  "numero": "1234",
  "emissao": "2026-12-01T10:00:00-03:00",
  "emitente": { "cnpj": "11222333000181", "nome": "EMPRESA FICTICIA COMERCIO LTDA", ... },
  "itens": [ ... ],
  "totais": { "valor_total": "500.00", ... },
  ...
}
```

O tipo do documento é detectado automaticamente: basta passar o arquivo.

> **Versão 2.0.0**: reescrita completa, incompatível com a série 1.x. Veja
> [Migrando da 1.x](#migrando-da-1x).

## Instalação

Requer Python 3.12 ou superior. A única dependência é o
[xmltodict](https://github.com/martinblech/xmltodict).

```bash
# como dependência de outro projeto
uv add extrator-xml-fiscal
pip install extrator-xml-fiscal

# só a ferramenta de linha de comando, isolada
uv tool install extrator-xml-fiscal
```

Para a versão em desenvolvimento, direto do GitHub:

```bash
pip install git+https://github.com/luizelias8/extrator-xml-fiscal
```

## Migrando da 2.x

A 3.0.0 tem uma única mudança incompatível: na **NFS-e Nacional**, o campo
`ibs_cbs` deixou de trazer os grupos `IBSCBS` como estão no XML e passou a ter
campos em português, como o restante da saída.

| 2.x (nomes do XML) | 3.0 |
|---|---|
| `ibs_cbs["declarado"]["cIndOp"]` | `ibs_cbs["declarado"]["codigo_operacao"]` |
| `ibs_cbs["declarado"]["valores"]["trib"]["gIBSCBS"]["CST"]` | `ibs_cbs["declarado"]["cst"]` |
| `ibs_cbs["declarado"]["valores"]["gReeRepRes"]` | `ibs_cbs["declarado"]["reembolsos"]` (lista) |
| `ibs_cbs["calculado"]["valores"]["uf"]["pIBSUF"]` | `ibs_cbs["calculado"]["ibs_uf"]["aliquota"]` |
| `ibs_cbs["calculado"]["totCIBS"]["gIBS"]["gIBSUFTot"]["vIBSUF"]` | `ibs_cbs["calculado"]["ibs_uf"]["valor"]` |
| `ibs_cbs["calculado"]["totCIBS"]["vTotNF"]` | `ibs_cbs["calculado"]["valor_total_com_ibs_cbs"]` |
| Valores como texto | Valores como `Decimal`, datas como `date` |

Em cada esfera (`ibs_uf`, `ibs_municipal` e `cbs`) do calculado, a alíquota e o
percentual de redução, que no XML ficam em `valores`, aparecem junto com o
valor, que no XML fica em `totCIBS`. Os demais documentos e campos não mudaram.

Quem precisar do formato antigo pode usar `extrair_bruto` ou fixar a versão:

```bash
pip install "extrator-xml-fiscal<3"
```

## Migrando da 1.x

A 2.0.0 é uma reescrita: o nome do pacote e do módulo (`extrator_xml_fiscal`)
continuam os mesmos, mas a API e os nomes dos campos mudaram.

| 1.x | 2.0 |
|---|---|
| `ExtratorNFe().processar_arquivo("nota.xml")` | `extrair("nota.xml")` |
| Uma classe por documento ou evento | Uma função só, que detecta o tipo |
| `dados["tipo_documento"] == "NFE"` | `dados["tipo"] == "NFe"` |
| `dados["identificacao"]["numero_nf"]` | `dados["numero"]` |
| `dados["emitente"]["razao_social"]` | `dados["emitente"]["nome"]` |
| `dados["produtos"]` | `dados["itens"]` |
| Valores como texto | Valores como `Decimal`, datas como `datetime` |

Quem ainda depende da API antiga deve fixar a versão:

```bash
pip install "extrator-xml-fiscal<2"
```

O código da série 1.x continua disponível na branch
[`v1.x`](https://github.com/luizelias8/extrator-xml-fiscal/tree/v1.x) e na tag
`v1.8.0`.

Alguns grupos que a 1.x extraía da NF-e ainda não têm equivalente normalizado
na 2.0 (veículo e medicamento). Até lá, eles estão disponíveis pelo
[modo bruto](#modo-bruto).

## Uso em Python

```python
from extrator_xml_fiscal import extrair, extrair_json

nota = extrair("nota.xml")

nota["tipo"]  # TipoDocumento.NFE (compara com "NFe")
nota["emitente"]["cnpj"]  # "11222333000181"
nota["totais"]["valor_total"]  # Decimal("500.00")
nota["emissao"]  # datetime(2026, 12, 1, 10, 0, tzinfo=...)

for item in nota["itens"]:
    print(item["descricao"], item["quantidade"], item["impostos"]["icms"]["cst"])

texto = extrair_json("nota.xml", indent=2)  # str com o JSON
```

A fonte pode ser um caminho (`str` ou `Path`), o conteúdo em `bytes` ou o
próprio XML em texto:

```python
extrair(Path("nota.xml"))
extrair(arquivo_zip.read("nota.xml"))  # bytes
extrair("<nfeProc ...>...</nfeProc>")  # texto que começa com "<"
```

### Erros

Todos os erros herdam de `ErroExtratorXML`:

| Exceção | Quando |
|---|---|
| `XMLInvalidoError` | Arquivo inexistente, vazio ou XML malformado |
| `TipoNaoSuportadoError` | XML válido, mas de um tipo que o pacote não reconhece |
| `ValorInvalidoError` | Número ou data malformado no XML; a mensagem indica a tag |

```python
from extrator_xml_fiscal import ErroExtratorXML, extrair

try:
    nota = extrair(caminho)
except ErroExtratorXML as erro:
    print(f"{caminho}: {erro}")
```

### Modo bruto

`extrair_bruto` devolve o XML inteiro como dicionário, sem normalizar: tags e
atributos com os nomes originais, todos os valores como texto. Use para campos
que os extratores ainda não cobrem ou para documentos sem extrator (como NFS-e
de padrões municipais), que vêm com `"tipo": None` em vez de erro.

```python
from extrator_xml_fiscal import extrair_bruto

r = extrair_bruto("nota.xml")
r["tipo"]  # TipoDocumento.NFE ou None
r["dados"]["nfeProc"]["NFe"]["infNFe"]["@Id"]  # "NFe3526..."
```

## Linha de comando

```bash
extrator-xml-fiscal nota.xml                   # imprime o JSON
extrator-xml-fiscal nota.xml --indent 2        # JSON formatado
extrator-xml-fiscal pasta/                     # JSON Lines: um documento por linha
extrator-xml-fiscal pasta/ -r                  # inclui subpastas
extrator-xml-fiscal pasta/ -r --saida json/    # um .json por XML, mantendo as subpastas
extrator-xml-fiscal nota.xml --bruto           # modo bruto
cat nota.xml | extrator-xml-fiscal -           # lê da entrada padrão
python -m extrator_xml_fiscal nota.xml         # sem o comando instalado
```

- Com um único arquivo, a saída é um JSON. Com vários arquivos ou uma pasta, é
  [JSON Lines](https://jsonlines.org/), e cada linha traz o caminho do XML na
  chave `arquivo`.
- Erros de um arquivo vão para a saída de erros sem interromper o lote, e um
  resumo (`12 processado(s), 1 com erro`) aparece ao final.
- Código de saída: `0` se tudo deu certo, `1` se algum arquivo falhou, `2` em
  uso incorreto.
- A saída é sempre UTF-8, inclusive no console do Windows.

Exemplo: soma do valor das NF-e de uma pasta com [jq](https://jqlang.org/):

```bash
extrator-xml-fiscal xmls/ | jq -s 'map(select(.tipo == "NFe") | .totais.valor_total | tonumber) | add'
```

## Documentos suportados

| Documento | `tipo` | O que é extraído |
|---|---|---|
| NF-e (modelo 55) | `NFe` | Identificação, emitente, destinatário, itens com ICMS, IPI, PIS, COFINS e IBS/CBS, totais, transporte, cobrança, pagamentos, informações adicionais e protocolo |
| NFC-e (modelo 65) | `NFCe` | O mesmo da NF-e, mais troco, QR Code e URL de consulta |
| CT-e (modelo 57) | `CTe` | Identificação, rota, participantes, tomador resolvido, valores e componentes, ICMS, IBS/CBS, carga, documentos transportados e protocolo |
| CT-e OS (modelo 67) | `CTeOS` | O mesmo do CT-e, com tomador direto e dados do serviço no lugar da carga |
| MDF-e (modelo 58) | `MDFe` | Identificação, carregamento e percurso, emitente, modal rodoviário detalhado, documentos por município de descarga, seguros, totais, lacres e protocolo |
| NFS-e Padrão Nacional | `NFSe` | Dados da autorização (número, emitente, valores calculados) e da DPS (prestador, tomador, intermediário, serviço, ISSQN, PIS/COFINS e retenções), mais o IBS/CBS declarado e o calculado. Também aceita a DPS sozinha, antes da autorização |
| Eventos de NF-e/NFC-e | `EventoNFe` | Cancelamento, carta de correção, manifestação do destinatário etc. |
| Eventos de CT-e | `EventoCTe` | Cancelamento, carta de correção, comprovante de entrega etc. |
| Eventos de MDF-e | `EventoMDFe` | Cancelamento, encerramento, inclusão de condutor etc. |
| Eventos de NFS-e Nacional | `EventoNFSe` | Cancelamento, confirmações e rejeições etc. |
| Inutilização de numeração de NF-e/NFC-e | `InutilizacaoNFe` | CNPJ, modelo, série, faixa de números, ano e justificativa, mais a resposta da SEFAZ em `retorno` |

Os documentos podem vir com o protocolo de autorização (`nfeProc`, `cteProc`,
`procEventoNFe`...) ou só assinados (`NFe`, `CTe`, `evento`...). Sem protocolo,
o campo `protocolo` (ou `retorno`, nos eventos) é `null`. O cancelamento de
NF-e também é reconhecido no envelope `procCancNFe`, usado por alguns sistemas,
que junta o evento enviado e a resposta da SEFAZ (nas variantes com `envEvento`
ou com `cancNFe`).

Todos os eventos têm o mesmo formato: `tipo_evento`, `descricao`, `chave`,
`sequencia`, `data_evento`, `autor`, `detalhes` e `retorno`.

### Ainda não cobertos

- **NFS-e de padrões municipais** (ABRASF e outros): use o modo bruto.
- **NF-e:** veículos novos (`veicProd`), medicamentos (`med`) e armamentos
  (`arma`) no item: use o modo bruto.
- **IBS/CBS por item (NF-e e CT-e):** a redução de alíquota e a tributação
  regular são extraídas; diferimento e devolução de tributos por item, crédito
  presumido, monofásico e compras governamentais ainda não.
- **CT-e:** os modais saem em `dados_modal` como estão no XML.
- **MDF-e:** os modais aéreo, aquaviário e ferroviário saem em `dados_modal`
  como estão no XML; pagamento do frete (`infPag`), produtos perigosos e
  entrega parcial não são extraídos.
- **NFS-e Nacional:** deduções e reduções (`vDedRed`) saem como estão no XML.
  No IBS/CBS, só são extraídos os grupos já encontrados em NFS-e reais; outros
  grupos do leiaute ainda não.

Para qualquer um desses casos, `extrair_bruto` dá acesso a todas as tags.

## Formato da saída

- **Nomes em português**, em `snake_case`: `emitente`, `valor_total`,
  `base_calculo`.
- **Valores, alíquotas e quantidades** vêm como `Decimal` em Python e como
  texto no JSON (`"500.00"`), para não perder precisão nem as casas decimais.
  Contagens e medidas inteiras (como a tara do veículo) vêm como número.
- **Datas** vêm como `datetime` (com fuso horário) ou `date` em Python e no
  formato ISO 8601 no JSON (`"2026-12-01T10:00:00-03:00"`).
- **Códigos ficam como no XML**, sem tradução: CST, CFOP, NCM, modalidade do
  frete, forma de pagamento. CNPJ, CPF, CEP e chaves de acesso são texto, para
  preservar os zeros à esquerda.
- **Campos ausentes:** os campos principais estão sempre presentes, com `null`
  quando não existem no XML. Grupos opcionais ausentes são `null`, e listas
  vazias são `[]`. Nos impostos (ICMS, PIS etc.), só os campos presentes
  aparecem, junto com o nome do grupo do XML em `grupo` (ex.: `"ICMS00"`).

Exemplo resumido de um item de NFC-e:

```json
{
  "numero": "1",
  "codigo": "P010",
  "descricao": "CAFE ESPRESSO",
  "ncm": "21011110",
  "cfop": "5102",
  "quantidade": "3.0000",
  "valor_unitario": "4.5000000000",
  "valor_total": "13.50",
  "creditos_presumidos": [],
  "declaracoes_importacao": [],
  "exportacoes": [],
  "rastreabilidade": [],
  "combustivel": null,
  "impostos": {
    "icms": {
      "grupo": "ICMS00",
      "origem": "0",
      "cst": "00",
      "base_calculo": "13.50",
      "aliquota": "18.0000",
      "valor": "2.43"
    },
    "ipi": null,
    "ii": null,
    "pis": { "grupo": "PISAliq", "cst": "01", "base_calculo": "13.50", "aliquota": "1.6500", "valor": "0.22" },
    "cofins": { "grupo": "COFINSAliq", "cst": "01", "base_calculo": "13.50", "aliquota": "7.6000", "valor": "1.03" },
    "difal": null,
    "imposto_seletivo": null,
    "ibs_cbs": null
  },
  "devolucao": null,
  "valor_total_item": null
}
```

## Segurança

XMLs com declarações de entidade (`<!ENTITY ...>`) são rejeitados com
`XMLInvalidoError`. Documentos fiscais não usam entidades, e isso protege
contra ataques de XXE e de expansão de entidades ("billion laughs").

## Desenvolvimento

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12+.

```bash
uv sync                 # cria o ambiente e instala as dependências
uv run pytest           # roda os testes (inclui os doctests de src/)
uv run ruff check .     # lint
uv run ruff format .    # formatação
```

Estrutura:

```
src/extrator_xml_fiscal/
  leitor.py        leitura do XML (xmltodict, sem namespaces)
  detector.py      identifica o tipo do documento
  conversores.py   texto -> Decimal, int, datetime, date
  serializacao.py  JSON
  cli.py           linha de comando
  extratores/      um módulo por documento (nfe, cte, mdfe, nfse, evento, evento_nfse)
tests/
  fixtures/        XMLs sintéticos usados nos testes
```

Para adicionar um documento: crie uma classe que herda de `Extrator` em
`extratores/`, defina `tipos` (e `force_list`, se houver tags repetíveis),
implemente `extrair`, decore com `@registrar` e importe o módulo em
`extratores/__init__.py`.

### Fixtures e fidelidade ao leiaute

Os XMLs de teste são **sintéticos**, com CNPJs e chaves fictícios. **Nunca
adicione XMLs reais ao repositório**, porque eles contêm dados de empresas e
pessoas (veja [tests/fixtures/README.md](tests/fixtures/README.md)).

Os extratores e as fixtures seguem os leiautes oficiais (NF-e 4.00, CT-e 4.00,
MDF-e 3.00, NFS-e Nacional 1.00 e as notas técnicas da Reforma Tributária),
mas **ainda não foram validados contra os XSD oficiais**. Os extratores de NF-e,
de NFS-e Nacional e dos seus eventos já foram conferidos com documentos reais
(processados localmente, fora do repositório); os de CT-e e MDF-e, ainda não.

## Licença

[MIT](LICENSE).
