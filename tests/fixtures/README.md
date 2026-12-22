# Fixtures de teste

Todos os XMLs desta pasta são **sintéticos**: foram escritos à mão para os testes
e não correspondem a documentos fiscais reais.

- CNPJs (`11222333000181`, `44555666000181`, `77888999000181`, `99888777000100`) e CPF
  (`12345678909`) são fictícios, com dígitos verificadores válidos.
- As chaves de acesso têm DV válido, mas nunca foram autorizadas por nenhuma SEFAZ.
- Assinaturas, digests e certificados são placeholders (base64 de textos como
  `FICTICIO-ASSINATURA`) e **não** são válidos.
- Os documentos se relacionam entre si: a NF-e 1234 é transportada pelo CT-e 890,
  que consta no MDF-e 45; os eventos se referem a esses documentos.

**Nunca adicione XMLs reais aqui.** Eles contêm dados de empresas e pessoas.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `nfe/nfe_autorizada.xml` | NF-e modelo 55 com protocolo, 2 itens, IBS/CBS, transporte e duplicatas |
| `nfe/nfce_autorizada.xml` | NFC-e modelo 65 com 1 item (testa `force_list`), sem destinatário, com troco |
| `nfe/nfe_sem_protocolo.xml` | NF-e assinada sem `nfeProc` (raiz `NFe`), destinatário pessoa física |
| `cte/cte_autorizado.xml` | CT-e modelo 57 rodoviário com protocolo |
| `cte/cte_os_autorizado.xml` | CT-e OS modelo 67 (fretamento de passageiros) com protocolo |
| `mdfe/mdfe_autorizado.xml` | MDF-e modelo 58 rodoviário com protocolo, reboque, seguro e lacres |
| `nfse/nfse_nacional.xml` | NFS-e do Padrão Nacional, com PIS/COFINS, IRRF retido, comércio exterior, obra e pedido |
| `eventos/evento_nfe_cancelamento.xml` | Cancelamento de NF-e (110111) |
| `eventos/evento_nfe_carta_correcao.xml` | Carta de Correção de NF-e (110110) |
| `eventos/evento_nfe_ciencia_operacao.xml` | Ciência da Operação, manifestação do destinatário (210210) |
| `eventos/evento_cte_cancelamento.xml` | Cancelamento de CT-e (110111) |
| `eventos/evento_mdfe_encerramento.xml` | Encerramento de MDF-e (110112) |
| `eventos/evento_nfse_cancelamento.xml` | Cancelamento de NFS-e Nacional (101101) |
| `inutilizacao/inut_nfe_pedido.xml` | Pedido de inutilização dos números 1240 a 1242 da série 1 (raiz `inutNFe`) |
| `inutilizacao/inut_nfe_retorno.xml` | Resposta da SEFAZ homologando essa inutilização (raiz `retInutNFe`) |

## Fidelidade ao leiaute

Os XMLs seguem a estrutura dos leiautes oficiais (NF-e 4.00, CT-e 4.00,
MDF-e 3.00, NFS-e Nacional 1.00), mas foram escritos de memória e **ainda não
foram validados contra os XSD**. A validação será feita ao implementar cada
extrator, com os schemas oficiais em `referencias/schemas/`.
