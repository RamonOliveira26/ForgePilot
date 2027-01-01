# Escopo do primeiro lote

O último ID deste lote é FP-18, ordinal 28. O índice inclui FP-01 a FP-18 e TO-01 a TO-10. Avaliar os pontos em aberto antes de ampliar a execução.

| Área | Exercitado | Validação parcial ou pendente |
|---|---|---|
| Base e reuso | Diário atômico, exclusão local, verificador de guia, instalação em diretório limpo | Windows físico, validação entre processos em Windows e migração de histórico externo |
| Contratos e identidade | Esquemas portáteis, digest, sessão curta, CSRF e escopos em memória | Todos os perfis públicos separados, autenticação de serviços com cofre e implantação nos clientes |
| Estado | WAL, integridade transacional, disputa de dois escritores, outbox e repetição segura | Migrações de versões de campo, ensaio de recuperação em outro host |
| Planos | Inspeção privada do ForgePilot, PostPilot, AgentForge, Controle Local, Ruby Identity, LifeCore e BidPilot (388 fichas) | Compatibilidade completa com CommonMark e demais variantes de planos |
| Contexto | Regras obrigatórias, seleção lexical, compactação, diagnóstico restrito, memória e controle de tentativas | Grafo semântico completo, medições de uso real e economia financeira |
| Execução | Fixture, processos POSIX, catálogo com isolamento exigido, verificação de conteúdo e Git, recuperação pós-commit | Windows nativo, sandbox externo completo, todos os pontos de queda, aprovação visual de alterações sensíveis e modelo real |
| MVP | Demonstração sintética, benchmark pareado e retomada | Uso direto em projetos arbitrários, testes físicos e produção |

Cada commit de implementação possui um trailer ForgePilot-Step. A revisão isolada de FP-13 teve falha de geração do arquivo de teste, corrigida em TO-07. Os testes de integração do último commit validam a árvore cumulativa. Os commits da demonstração ficam somente no clone temporário.

O teste de importação das sete revisões privadas leu 64 + 80 + 100 + 45 + 51 + 26 + 22 = 388 fichas. As etapas numéricas de LifeCore e BidPilot são normalizadas com preservação do ID de origem. O teste offline de 72 observações mediu 52.506 bytes na referência e 49.233 no modo compacto. Não há medição de tokens do provedor.

## Segundo lote até TO-12

- FP-19 a FP-22. Ensaios de concorrência em SQLite, exclusão por raiz Git, expiração, comandos, orçamento e projeção por histórico. Os limites de CPU e disco são reservas declaradas na admissão. Não substituem isolamento do processo. O histórico de custos, a previsão e a política de retomada são componentes locais. Não há conexão a contadores reais de uma assinatura.
- FP-23, FP-24 e TO-11. A matriz mantém versões e evidências referenciadas. A invalidação depende de informar as mudanças nos hashes e no ambiente. O exportador protege os arquivos no host e verifica a validade na leitura gerenciada. Não apaga cópias baixadas. Não há estimativa de economia financeira.
- FP-25 e FP-26. O painel importa planos para inspeção e aprovação. Somente o cenário integrado usa o agente simulado e escreve no clone descartável. ChromeDriver é opcional em scripts/check.py no GitHub Actions. Para repetir, use python -m scripts.browser com ChromeDriver local. A matriz de quatro requisitos e o diff grande são injetados apenas no ensaio. O painel não faz execução genérica de planos externos nem acompanha automaticamente mudanças no checkout.
- FP-27 e FP-28. Testes de leitura com dois projetos e decisões concorrentes com credenciais de laboratório. A API hospeda o lado do ForgePilot. Ainda falta o cliente físico do Controle Local. O ensaio não prova reautenticação em dispositivo real. O diário de eventos da demonstração é construído de recibos persistentes após a execução. A janela de paginação não é expurgo físico.
- TO-12 e M18. Com PostPilot_LinkedIn em 50171abd52b2070242918c0a7eb552eb3c2e95b7, o Reader aceitou seis eventos e drain projetou seis fatos em receptor simulado. Reinício sem nova entrega e revogação verificada em loopback. Sem chamada à API de ingestão, LifeCore ou parceiro social. PP-58, PP-69 e produção permanecem independentes. Consulte [os passos reproduzíveis](host.md).
