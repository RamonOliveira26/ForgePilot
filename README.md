# ForgePilot

Controlador local de desenvolvimento assistido. Este MVP valida a execução com **agente simulado, Git real e testes locais**. O modo de demonstração nunca chama um provedor, envia código, acessa o AgentForge ou modifica um repositório pessoal.

## Executar a demonstração

Ambiente de referência · Python 3.12, Git e Linux ou WSL2. Use uma conta comum e sistema de arquivos local. O supervisor de processos usa POSIX. O worker nativo do Windows ainda não está validado.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock .
python scripts/check.py
forgepilot demo
forgepilot run status quickstart
forgepilot run report quickstart
forgepilot tokens benchmark --offline
```

A demonstração cria uma origem descartável e um clone sem remoto em ~/.forgepilot/demos/quickstart. Configure FORGEPILOT_HOME antes do início para trocar a pasta privada. O resultado esperado são três commits, quatro tentativas, uma falha corrigida, zero chamadas reais e custo desconhecido. Repetir a demonstração consulta o resultado após verificar o estado do clone. Para outro ensaio, escolha um ID novo.

```bash
forgepilot run start ensaio02 --approve-demo
forgepilot run status ensaio02
forgepilot run report ensaio02
```

Uma interrupção após etapa confirmada permite retomar pelo mesmo comando. Para inspecionar um recibo perdido depois do commit, use o procedimento abaixo. Substitua os caminhos conforme o seu ensaio.

```bash
base="$HOME/.forgepilot/demos/ensaio02"
forgepilot run inspect "$base/copy" "$base" DEMO-03
forgepilot run reconcile "$base/copy" "$base" DEMO-03 --dry-run
```

Só solicite --apply depois de conferir o estado recuperável. A recuperação de recibo exige que o commit em questão seja o HEAD, com assunto, pai, árvore e branch corretos. Alterações parciais ou tentativas de custo desconhecido ficam para revisão.

## Inspecionar um guia próprio

O nome do alvo deve coincidir com o cadastro do plano. Use caminhos locais e um repositório próprio confiável, com branch nomeada e HEAD. A inspeção mostra os prompts na saída local. Não publique esse resultado.

```bash
forgepilot project inspect /caminho/projeto
forgepilot project add /caminho/projeto
forgepilot plan inspect /caminho/plano.md
forgepilot plan import /caminho/plano.md
forgepilot plan preview /caminho/plano.md Demo /caminho/projeto
forgepilot plan approve /caminho/plano.md Demo /caminho/projeto DIGEST_DA_PREVIA
forgepilot context explain /caminho/projeto NomeDoSimbolo
forgepilot context preview /caminho/projeto /caminho/plano.md --stage DEMO-01
forgepilot tokens inspect /caminho/plano.md
```

Para testar os comandos acima, use plan.md e source dentro da pasta quickstart. Para outros formatos, acrescente pp, af ou legacy ao comando plan inspect. Os importadores usam um subconjunto de Markdown com títulos e cercas. Planos legados e alvos adicionais exigem revisão. A aprovação é local, expira e não inicia uma execução de código de terceiros.

## Token Optimizer

O empacotador mantém as regras e o trabalho obrigatório. Ele descarta duplicatas exatas do contexto auxiliar e recusa estouro do conteúdo obrigatório. O benchmark usa 12 casos, 3 repetições e 2 modos. O relatório contém bytes UTF-8, tempos e falhas. Contagem de tokens do provedor, cota e preço continuam desconhecidos. Os arquivos benchmark.md e benchmark.json do ensaio ficam na pasta privada.

## API local

Use forgepilot serve no terminal interativo. Consulte /healthz e /readyz em http://127.0.0.1:8071 e encerre com Ctrl+C. O vínculo temporário da sessão está disponível somente no terminal. Não exponha portas na rede. Os esquemas em contracts/v1 são uma proposta parcial de interoperabilidade. Abra a raiz do servidor para o painel de projetos. Veja o [manual da ponte local](docs/forgepilot/host.md) e os [limites dos ensaios](docs/forgepilot/aceite.md).

## Estado da implementação

- O comando run start aceita apenas o cenário sintético fornecido. O adaptador CLI de Codex requer um ambiente isolado separado e não foi homologado com modelo real. O ensaio autorizado permanece em FP-44.
- A descoberta de arquivos é lexical. O cache de testes auxiliares é local ao processo. Os testes obrigatórios não usam esse cache. O histórico de despesas pagas não é estimado.
- A execução de suítes externas requer um executor de isolamento aprovado. O clone isolado por si só não é uma barreira de segurança. Não use este protótipo para código de terceiros, dados sensíveis ou PRD.
- Veja o [inventário e progresso](docs/forgepilot/progresso.md), a [matriz de reuso](docs/forgepilot/reuso.md) e as [pendências de validação](docs/forgepilot/aceite.md).
