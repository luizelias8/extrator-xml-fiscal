# extrator-xml-fiscal

Pacote Python para extrair dados de XMLs fiscais brasileiros e devolvê-los em JSON.

> Projeto em desenvolvimento.

## Documentos planejados

- NF-e (modelo 55) e NFC-e (modelo 65)
- CT-e (modelo 57) e CT-e OS (modelo 67)
- MDF-e (modelo 58)
- NFS-e (Padrão Nacional)
- Eventos (cancelamento, carta de correção, manifestação do destinatário etc.)

## Desenvolvimento

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12+.

```bash
uv sync
uv run extrator-xml-fiscal
```
