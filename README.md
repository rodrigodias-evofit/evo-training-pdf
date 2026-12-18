# evo-training-pdf

Serviço que desenha os PDFs do Evo-Training. Só a API o chama, por rede interna, na porta 4312.

As duas rotas devolvem o PDF com o relatório de QA, ou `qa_failed` sem PDF. O PDF do WOD tem sempre uma página: o serviço diminui a letra até o conteúdo caber e reprova quando nem a menor letra cabe.

## Rotas

| Rota | Resposta |
|---|---|
| `GET /healthz` | `200` com `{"ok":true}` (a versão do WeasyPrint fica só no log de partida) |
| `POST /v1/render/week` | `200` com `status` `ok` ou `qa_failed`. Recusas, nesta ordem: `401 SIGNATURE_INVALID`, `422 PAYLOAD_TOO_LARGE`, `422 REQUEST_ID_REQUIRED`, `422 INVALID_PAYLOAD`, `503 BUSY` (com `Retry-After`) e `500 RENDER_FAILED` |
| `POST /v1/render/wod` | As mesmas respostas da semana. As duas rotas dividem a mesma fila |

Um pedido sem assinatura válida recebe sempre `401`, qualquer que seja o outro problema dele.

## Assinatura

- `X-Evo-Timestamp`: hora em segundos. O serviço recusa diferença maior que 60 s.
- `X-Evo-Signature`: `v1=<hex>`, com HMAC-SHA-256 de `timestamp + "." + SHA-256(corpo)`.
- `X-Evo-Request-Id`: identificador do pedido. O serviço recusa a repetição do mesmo par de identificador e hora. O registro de repetidos fica na memória: rode um processo só.

## Configuração

`PDF_SHARED_SECRET` é obrigatória e tem pelo menos 32 bytes. Sem ela, o serviço não inicia.

## Testes

O Mac não tem a biblioteca Pango. Por isso os testes rodam no contêiner, sem rede. A imagem de teste não guarda segredo: o `scripts/verificar` sorteia um `PDF_SHARED_SECRET` e o passa com `docker run -e`. Depois dos testes, o mesmo script audita as dependências travadas com o `pip-audit`, fora do contêiner.

```
scripts/verificar    # sem `heavy` por fora: cada passo pesado já usa a fila
```

Depois de mudar uma versão em `pyproject.toml`, rode `heavy uv lock`. O `exclude-newer` desse arquivo limita a data dos pacotes.

## Execução sem rede

```
docker run -d --network none -m 768m --read-only --tmpfs /tmp -e PDF_SHARED_SECRET evo-training-pdf:dev
```

O serviço não acessa a rede, não grava o corpo do pedido em disco e não o registra.

## Fontes

As fontes ficam em `assets/fonts`. A origem e a licença estão em `assets/fonts/SOURCE.md` e `assets/fonts/OFL.txt`.
