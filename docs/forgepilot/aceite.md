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
