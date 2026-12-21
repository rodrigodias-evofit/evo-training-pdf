# Evo-Training · Gerador de PDF

O serviço usa Python 3.13 e WeasyPrint. Leia o README e, quando existir, `../RETOMADA.md`. A API enfileira os pedidos e armazena os arquivos. O gerador recebe o conteúdo assinado e devolve o PDF e o relatório de qualidade.

## Identidade e conteúdo

- A paleta Ginga, modelo 7, está em `src/evo_pdf/css.py`. O fundo é claro, os painéis são brancos, o verde identifica blocos, o amarelo destaca a semana e o azul identifica cargas e links. A cor da equipe aparece no marcador do cabeçalho escuro e passa pela verificação de contraste.
- Mantenha o formato A4 horizontal das semanas, o WOD em uma página e a área para preenchimento à mão. As páginas curtas têm mais espaço para os dados. Verifique também os casos densos.
- A geração deve preservar todos os textos e links, a numeração e a distância até o rodapé. Os arquivos antigos ficam armazenados na API. Para validar uma mudança visual em uma semana publicada, peça nova geração pelo fluxo do treinador e confira o download pelo aluno.

## Verificação

Use o contêiner de teste indicado no README. Neste Mac, confira o espaço antes de usar Docker e rode os comandos pesados pela fila `heavy`. Confira `tests/golden`, `tests/unit/test_theme.py` e `tests/unit/test_slack_guard.py`. Compare o esquema de renderização com a cópia da API. Mantenha as fontes locais e os dados pessoais fora dos logs.
