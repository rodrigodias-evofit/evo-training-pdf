# Desempenho e rede do PDF (critério 13 da HIST-ET-028)

## Medida registrada

Data: 18/12/2026. Máquina: MacBook Air M1 com 8 GB de RAM. Docker 29.8.2 com 8 CPUs e 4 GB para os contêineres.

A medida roda na imagem `runtime`, como o serviço roda: sem rede, com 768 MB, disco só de leitura e o usuário 10001.

| Carga | Limite | 5 medidas (s) | Páginas | A4 | Problemas de QA |
|---|---|---|---|---|---|
| Semana de 7 dias com 40 exercícios (fora o aquecimento) | 30 s | 0,61; 0,53; 0,54; 0,54; 0,52 | 11 | sim | nenhum |
| WOD de 12 linhas em 3 blocos | 10 s | 0,29; 0,27; 0,33; 0,28; 0,27 | 1 | sim | nenhum |

- A primeira medida de cada carga inclui a carga das fontes.
- O tempo conta a validação do pedido, o desenho, as regras de QA e a gravação do PDF.
- O pico de memória do contêiner foi 108 MB.
- O serviço fez 0 tentativas de rede: `connect`, `connect_ex`, `create_connection` e `getaddrinfo` falham e anotam a tentativa.

## Como medir de novo

Rode na fila, sozinho, depois de conferir `df -h /System/Volumes/Data` (10 GB livres ou mais):

```
heavy docker build --target runtime -t evo-training-pdf:dev .
heavy docker run --rm --network none -m 768m --read-only --tmpfs /tmp \
  -v "$PWD/scripts/medir_pdf.py:/medir/medir_pdf.py:ro" -v "$PWD/contract/examples:/medir/examples:ro" \
  evo-training-pdf:dev python /medir/medir_pdf.py /medir/examples 5
```

A saída é um JSON com `"ok": true`. O código de saída é 1 quando uma medida passa do limite, uma página não é A4, o QA reprova ou o serviço tenta rede.

## Testes

`tests/test_perf.py` e `tests/test_offline.py` usam as mesmas cargas (`scripts/medir_pdf.py`). Eles rodam em `scripts/verificar` e no CI do GitHub, no contêiner de teste sem rede, pela rota assinada:

- `tests/test_perf.py` exige a semana em até 30 s e o WOD em até 10 s, com página A4 e nenhum problema de QA. Os limites são os do critério, e o tempo medido ficou abaixo de 4% deles. Por isso o teste não depende da velocidade da máquina do CI.
- `tests/test_offline.py` faz `socket.connect` falhar e prova que a semana e o WOD não tentam conectar, mesmo com os links de vídeo no PDF.
