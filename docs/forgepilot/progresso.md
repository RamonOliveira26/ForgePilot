# ForgePilot · Inventário e progresso

Plano 2 · 64 entregas previstas. Neste lote, ordinais 1–28. O índice abaixo descreve destinos, não conclusões. Cada entrada posterior indica a validação local. O SHA e o resultado remoto ficam no diário externo.

## FP-01 · Base EMPTY

Repositório público vazio. Desenvolvimento em Linux com Python 3.12 e Git. O host final previsto é Windows nativo com dados privados fora dos clones. WSL é outro namespace e precisa de teste de conectividade. Sem checkout local do host e Android, pareamento e homologação ficam pendentes. LifeCore tem contrato de integração por serviço e testes próprios. Sem credenciais, aparelho físico ou PRD neste lote.

Fontes externas em leitura. AgentForge na revisão 825b40f fornece utilitários de diário e avaliação. PostPilot consome apenas marcos autorizados. Nunca executar o Markdown importado como shell. Cada efeito Git exige base e recibo. O executor não confirma a própria alteração. Voz não autoriza ações críticas.

O primeiro commit de um repositório vazio via API contém este documento único. As regras para contribuidores e o inventário separado seguem na próxima entrega.

Verificação offline · 64 fichas High, 51 F, 7 C, 6 L, dependências anteriores e trailers únicos. Nenhum código prévio a testar.

## Índice de destinos

- FP-01 · ForgePilot · Inventário e limites das três bases
- TO-01 · ForgePilot · Reuso verificável e diário privado
- FP-02 · ForgePilot · Aplicação local e suíte reproduzível
- TO-02 · ForgePilot · Medição de entrada, saída e orçamento de chamada
- FP-03 · ForgePilot · Protocolo v1 e exemplos compartilhados
- FP-04 · ForgePilot · Banco, eventos e migrações
- FP-05 · ForgePilot · Autenticação local e permissões
- FP-06 · ForgePilot · Cadastro de repositórios e tecnologias
- FP-07 · ForgePilot · Leitura do Markdown nativo
- FP-08 · ForgePilot · Compatibilidade com seus quatro planos
- TO-03 · ForgePilot · Importação econômica de PostPilot e AgentForge
- FP-09 · ForgePilot · Dependências e políticas de execução
- FP-10 · ForgePilot · Prévia, orçamento e autorização do plano
- FP-11 · ForgePilot · Área de trabalho isolada e base Git
- TO-04 · ForgePilot · Índice local de arquivos e símbolos relevantes
- TO-05 · ForgePilot · Montagem determinística da ficha e compactação
- TO-06 · ForgePilot · Memória de projeto, deltas e retomada curta
- FP-12 · ForgePilot · Adaptador do Codex e esforço por etapa
- FP-13 · ForgePilot · Processos, saída e cancelamento
- TO-07 · ForgePilot · Diagnóstico compacto e filtragem de logs
- FP-14 · ForgePilot · Testes por projeto e evidências
- TO-08 · ForgePilot · Testes locais e reaproveitamento de evidências válidas
- FP-15 · ForgePilot · Revisão de mudanças e reparo limitado
- TO-09 · ForgePilot · Orçamento, reparo incremental e esforço fixo
- FP-16 · ForgePilot · Commit único e recibo verificável
- FP-17 · ForgePilot · Retomada após queda e reconciliação
- TO-10 · ForgePilot · Benchmark pareado e prova de economia do MVP
- FP-18 · ForgePilot · MVP pela CLI com Token Optimizer
- FP-19 · ForgePilot · Fila durável e paralelismo entre projetos
- FP-20 · ForgePilot · Pausa, retomada, fila e parada segura
- FP-21 · ForgePilot · Limites de uso, espera e controle de custo
- FP-22 · ForgePilot · Previsão de término e histórico de esforço
- FP-23 · ForgePilot · Rastreabilidade de requisitos e evidências
- FP-24 · ForgePilot · Auditoria, versões e documentação gerada
- TO-11 · ForgePilot · Painel de economia, desperdício e regressão
- FP-25 · ForgePilot · Painel de projetos e execuções
- FP-26 · ForgePilot · Revisão de código e matriz visual
- FP-27 · ForgePilot · Leitura e eventos para o Controle Local
- FP-28 · ForgePilot · Pedidos, confirmação e decisão única
- TO-12 · ForgePilot · Marcos técnicos mínimos para o PostPilot
- FP-29 · Controle Local · Adaptador do host do Controle Local
- FP-30 · Controle Local · Projetos no Android e painel de controle
- FP-31 · Controle Local · Controle de execução no Android
- FP-32 · Controle Local · Alertas privados e recuperação no celular
- FP-33 · LifeCore · Extensão isolada no LifeCore
- FP-34 · LifeCore · Recepção de estado e histórico mínimo
- FP-35 · LifeCore · Resumo de projetos e alertas pessoais
- FP-36 · LifeCore · Consulta de voz e privacidade no Echo
- FP-37 · LifeCore · Solicitação de pausa e retomada
- FP-38 · Controle Local · Ponte de saída Controle Local–LifeCore
- FP-39 · Controle Local · Confirmação cruzada com retorno ao LifeCore
- FP-40 · ForgePilot · Testes de contrato e falhas de integração
- FP-41 · ForgePilot · Privacidade, retenção e restauração
- FP-42 · ForgePilot · Carga, estabilidade e observabilidade
- FP-43 · ForgePilot · Empacotamento Windows e instalação local
- FP-44 · ForgePilot · Ensaio autorizado com Codex real
- FP-45 · Controle Local · Validação com notebook e Android físicos
- FP-46 · LifeCore · Validação do assistente com os três serviços
- FP-47 · ForgePilot · Regressão cruzada e versão candidata
- FP-48 · ForgePilot · Manual de operação e auditoria pré-release
- PRD-01 · ForgePilot · Empacotamento de release e reversão automatizada
- PRD-02 · ForgePilot · Homologação do artefato imutável e ensaio de retorno
- PRD-03 · ForgePilot · Pré-voo do destino e plano de promoção
- PRD-04 · ForgePilot · Lançamento em produção, observação e aceite final

- TO-01 · adapta diario e inventaria componentes de origem · python -m unittest discover · base 2cc7b50242

- FP-02 · inicializa cli api e testes locais · python scripts/check.py · base 8b447f4834

- TO-02 · mede pacotes e distingue uso informado de estimativas · python scripts/check.py · base 5b1ffe5137

- FP-03 · publica esquemas e cenarios de compatibilidade · python scripts/check.py · base ad1041a921

- FP-04 · persiste planos tentativas e eventos · python scripts/check.py · base 946a79970e

- FP-05 · restringe painel clientes e projetos · python scripts/check.py · base e688828811

- FP-06 · cataloga raizes git e detecta ferramentas · python scripts/check.py · base 3bd809ae4e

- FP-07 · importa manifesto e prompts com posicoes · python scripts/check.py · base 9ba468b146

- FP-08 · converte guias legados com revisao explicita · python scripts/check.py · base 19f5b10185

- TO-03 · interpreta postpilot e agentforge sem executar conteudo · python scripts/check.py · base b388779a07

- FP-09 · valida grafo alvos e permissoes do plano · python scripts/check.py · base 2790dbffc3

- FP-10 · adiciona simulacao e aprovacao versionada · python scripts/check.py · base 44a052c6a1

- FP-11 · isola execucoes e preserva a base original · python scripts/check.py · base 6bc59b5dd4

- TO-04 · seleciona arquivos por simbolo escopo e dependencias · python scripts/check.py · base e8f6d60555

- TO-05 · empacota uma etapa com restricoes obrigatorias · python scripts/check.py · base 40944373a4

- TO-06 · grava resumos locais vinculados a evidencias · python scripts/check.py · base 03cb57866b

- FP-12 · seleciona modelo esforco e saida estruturada · python scripts/check.py · base 2808ad65de

- FP-13 · controla processos e valida respostas do agente · python scripts/check.py · base 02de47eada
Correção de FP-13 em TO-07 · o fechamento de um bloco de shell ficou no teste anterior. Suíte do supervisor repetida nesta revisão.

- TO-07 · resume falhas localmente e elimina repeticoes · python scripts/check.py · base b204cd7ead

- FP-14 · executa suites autorizadas e guarda evidencias · python scripts/check.py · base 14f60de30b

- TO-08 · reutiliza resultados deterministas por entrada verificada · python scripts/check.py · base 038a4f4f71

- FP-15 · valida escopo e limita ciclos de correcao · python scripts/check.py · base 8d474f84da

- TO-09 · limita repeticao sem alterar o esforco do plano · python scripts/check.py · base a8e1c56216

- FP-16 · garante um commit por etapa aprovada · python scripts/check.py · base c359e5e153

- FP-17 · reconcilia git banco e tentativas interrompidas · python scripts/check.py · base 2a59bbcfd1

- TO-10 · compara contexto custo qualidade e retrabalho · python scripts/check.py · base fb78620597

- FP-18 · valida plano local do inicio ao recibo · python scripts/check.py · base 9ecf36f101

- FP-19 · fila durável · python scripts/check.py · base 9d2b3edbe6

- FP-20 · aplica comandos idempotentes nos pontos seguros · python scripts/check.py · base f2a33b145a

- FP-21 · controla cotas espera e gastos por execucao · python scripts/check.py · base fe03330f42

- FP-22 · estima conclusao com historico e caminho critico · python scripts/check.py · base fdabc6109f

- FP-23 · vincula requisitos testes commits e homologacao · python scripts/check.py · base 4169508260

- FP-24 · compara entregas e exporta relatorios revisaveis · python scripts/check.py · base c6ec1225b2

- TO-11 · compara eficiencia por versao e sinaliza desperdicio · python scripts/check.py · base b6a6d06c0d

- FP-25 · entrega painel privado de projetos e filas · python scripts/check.py · base ed74b2fbab

- FP-26 · conecta diffs evidencias e matriz de requisitos · python scripts/check.py · base b1a2cd5cc8

- FP-27 · publica snapshots e eventos autenticados · python scripts/check.py · base 4bec1665aa

- FP-28 · vincula acoes remotas a desafios de uso unico · python scripts/check.py · base 91f80bea81

- TO-12 · entrega projecao editorial de leitura para postpilot · python scripts/check.py · base 9bc132708e
