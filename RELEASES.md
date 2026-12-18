# Versões

## v0.8.0 | 18/12/2026 | Rede interna

**Entrou**
- O serviço de PDF roda numa rede Docker interna. A API chega nele, mas ele não sai para a internet (ensaio em `evo-training-api/docs/rede-pdf.md`).
- Os agentes de código não leem os arquivos de segredo.

**Como voltar:** coloque a imagem da v0.7.1.

## v0.7.1 | 18/12/2026 | Correções da auditoria de segurança

**Entrou**
- A imagem não leva mais segredo de teste. O servidor não manda o cabeçalho `Server`, e `/healthz` responde só `{"ok":true}`.
- A imagem é fixada por digest e tem HEALTHCHECK. O CI roda `pip-audit`.

**Testes:** a verificação completa passou, com a imagem Docker.

**Como voltar:** coloque a imagem da v0.7.0.

## v0.7.0 | 18/12/2026 | Sprint 6, desempenho e rede

**Entrou**
- Testes de desempenho e de rede: semana de 7 dias com 40 exercícios em 0,6 s e WOD em 0,3 s, em contêiner sem rede (limites 30 s e 10 s); nenhuma tentativa de rede. Medida em `docs/desempenho.md`.

**Testes:** 718 testes no contêiner sem rede e a verificação do GitHub.

**Como voltar:** Coloque a imagem da v0.6.0.

## v0.6.0 | 18/12/2026 | Sprint 5, PDF do WOD

**Entrou**
- PDF do WOD: esquema próprio, sem nome, resultado nem observações.

**Testes:** verificação completa do GitHub e o teste real do sprint 5, com o serviço em contêiner.

**Como voltar:** Coloque a imagem da v0.5.0.

## v0.5.0 | 17/12/2026 | Sprint 4, PDF da semana e treino sem internet

**Entrou**
- A API passou a pedir o PDF da semana. O teste de ponta a ponta confere a carga que a API envia.

**Testes:** verificação completa do GitHub e o modo `scripts/verificar --e2e-payload`.

**Como voltar:** Coloque a imagem da v0.4.0.

## v0.4.0 | 17/12/2026 | Sprint 3, semana do aluno, IA, revisão e aprovação

**Entrou**
- PDF da semana: capa, índice, dias, cargas, acompanhamento e checagem de qualidade.

**Testes:** verificação completa do GitHub.

**Sem teste ou com limite conhecido**
- A API ainda não pede o PDF. A ligação chega no sprint 4.

**Como voltar:** Coloque a imagem da v0.3.0.

## v0.3.0 | 17/12/2026 | Sprint 2, método, ficha e autorizações

**Entrou**
- Nada mudou neste repositório. A etiqueta marca o conjunto do sprint 2.

**Testes:** os mesmos 171 da v0.2.0.

**Como voltar:** Coloque a imagem da v0.2.0.

## v0.2.0 | 17/12/2026 | Sprint 1, acesso e equipes

**Entrou**
- Tema com a cor da equipe e conferência de contraste.

**Testes:** 171 testes em contêiner sem rede, na verificação completa do GitHub.

**Sem teste ou com limite conhecido**
- As rotas de geração respondem `501` até a v0.4.0.
- O serviço precisa rodar com um processo só, porque o registro de pedidos repetidos fica na memória.

**Como voltar:** Coloque a imagem da v0.1.0.

## v0.1.0 | 17/12/2026 | Sprint 0, fundação

**Entrou**
- Serviço sem acesso à rede, com pedido assinado, `/healthz`, fontes próprias e medida de folga da página.
- As rotas de geração respondem `501` até a v0.4.0.

**Testes:** 115 testes em contêiner sem rede. `scripts/verificar` terminou sem erro.

**Sem teste ou com limite conhecido**
- O arquivo de integração contínua não rodou no GitHub.
- O serviço precisa rodar com um processo só, porque o registro de pedidos repetidos fica na memória.

**Como voltar:** Primeira versão: não há anterior.
