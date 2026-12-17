# evo-training-pdf

Serviço que desenha os PDFs do Evo-Training. Só a API o chama, por rede interna, na porta 4312.

Nesta versão (0.1.0), as duas rotas de desenho conferem a assinatura e respondem `501`. O desenho das páginas ainda não existe.

## Rotas

| Rota | Resposta |
|---|---|
| `GET /healthz` | `200` com `{"ok":true,"weasyprint":"70.0"}` |
| `POST /v1/render/week` e `POST /v1/render/wod` | `401 SIGNATURE_INVALID`, `422 PAYLOAD_TOO_LARGE`, `422 REQUEST_ID_REQUIRED` ou `501 NOT_IMPLEMENTED`, conferidos nesta ordem |

Um pedido sem assinatura válida recebe sempre `401`, qualquer que seja o outro problema dele.

## Assinatura

- `X-Evo-Timestamp`: hora em segundos. O serviço recusa diferença maior que 60 s.
- `X-Evo-Signature`: `v1=<hex>`, com HMAC-SHA-256 de `timestamp + "." + SHA-256(corpo)`.
- `X-Evo-Request-Id`: identificador do pedido. O serviço recusa a repetição do mesmo par de identificador e hora. O registro de repetidos fica na memória: rode um processo só.

## Configuração

`PDF_SHARED_SECRET` é obrigatória e tem pelo menos 32 bytes. Sem ela, o serviço não inicia.

## Testes

O Mac não tem a biblioteca Pango. Por isso os testes rodam no contêiner, sem rede.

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
