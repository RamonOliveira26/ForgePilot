# Ponte local v1

Use o mesmo usuário do sistema e diretório FORGEPILOT_HOME para o serviço e o CLI. Inicie com `forgepilot serve` no terminal. O servidor escuta em 127.0.0.1:8071. Acesse a raiz no navegador e informe o código de 60 segundos. Use a raiz vazia, cadastre, importe a demonstração sem arquivo, aprove e inicie. O identificador local aparece no cartão. Somente demonstrações integradas podem ser vinculadas nesta versão.

Para uma identidade de leitura do Controle Local, execute `forgepilot bridge pair ID --project projeto1 --run ensaio1`. Escolha referências opacas sem dados privados. O terminal informa apenas o vínculo. O arquivo privado fica em console/<digest do titular>/private/<vínculo>.json dentro da área de dados. Restrinja ao usuário do serviço. O consumidor no host usa Authorization Bearer e audiência control. Nunca encaminhe o segredo ao aparelho.

Consulte `forgepilot bridge status VINCULO`. Para rotacionar, use `forgepilot bridge revoke VINCULO`, descarte a credencial antiga e pareie novamente. Validade de uma hora. Um vínculo por execução e audiência. GET /v1/projects lista o projeto autorizado. GET /v1/runs/ensaio1 fornece a posição atual. GET /v1/runs/ensaio1/events?limit=50 entrega até 100 eventos, com repetição segura por event_id. Grave a posição somente após processar a página, usando after na próxima consulta. A janela de leitura cobre os últimos 1.000 registros. Após 410, recupere o snapshot e retome do cursor dele. Não infira entrega dos marcos perdidos. A opção changes.read depende de concessão explícita no host e só expõe linhas numéricas da demonstração.

Os esquemas mínimos da FP-04 são propostas iniciais. As respostas paginadas e o snapshot ampliado do host incluem campos novos. Clientes que rejeitam campos adicionais precisam de validação de compatibilidade antes do uso.

## Decisões locais

O parâmetro opcional `--device telefone1` no pareamento de control habilita os quatro escopos actions. O arquivo separado em devices/<vínculo>.json contém a chave de prova do dispositivo. A distribuição ao cliente confiável e a reautenticação do aparelho ficam a cargo do Controle Local. Não copie esse arquivo para o cliente de leitura. A revogação do vínculo também invalida os desafios. Sem cliente confiável utilize apenas leitura.

Envie a /v1/requests via POST version 1, request_id, run, device, origin (android ou lifecore) e action (start, pause, resume ou cancel). LifeCore só pode solicitar pause e resume. O desafio tem validade de até 90 segundos. O cliente confiável deve confirmar o conteúdo integral com o usuário e autenticar novamente antes de assinar. Use o formato de actions.sign e POST em /v1/requests/{id}/decision com device, accept, authenticated (segundos Unix) e proof. O canal de teste usa HMAC e não atesta hardware físico. Use GET em /v1/requests/{id} para verificar o resultado ou POST no sufixo /cancel para retirar pedido ainda não decidido.

Um recibo pendente representa uma intenção. A execução local consome a fila após a resposta e em fronteiras de etapa. A demonstração não interrompe commit em curso. A retomada reutiliza recibos. Se o processo morrer ou todos os workers estiverem ocupados, reconcilie o estado local antes de retomar. Não há daemon de recuperação automática.

## Leitura pelo PostPilot

1. Conclua uma demonstração local pelo painel. Use a mesma instalação do ForgePilot e substitua ID pelo identificador do cartão. Escolha referências opacas aprovadas pelo titular. A opção own identifica o próprio PostPilot para impedir autorreferência.
2. Execute `forgepilot bridge pair ID --audience postpilot --project alpha --run run-a --alias demo --own self-id`. A resposta indica o diretório privado do perfil e o vínculo. O arquivo inclui credencial exclusiva por execução e chaves locais. Não o inclua no Git. O vínculo tem somente projects.read, runs.read e events.read. Nunca forneça --device ao PostPilot.
3. Confira o perfil e a compatibilidade do contrato. O CLI deixa contract_confirmed falso. Somente o responsável pelo pareamento deve habilitá-lo após verificar projeto, execução, alias, versão e porta. O agente de saída do PostPilot deve estar no mesmo host IPv4. A porta de loopback de um contêiner separado é outra.
4. Para testar sem produção, use Python 3.12 com as dependências dos dois projetos e um checkout revisado do PostPilot. Execute na raiz do ForgePilot em Linux ou WSL2, com porta 8071 livre e sem o servidor interativo aberto.

```sh
python -m unittest tests.test_editorial
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:/caminho/do/PostPilot_LinkedIn python -m scripts.verify_postpilot
```

O primeiro teste é autocontido. O segundo usa Reader e drain da cópia local do PostPilot, inicia um servidor descartável, usa seis marcos de uma demonstração com Git real e substitui a entrega por uma função em memória. Nenhuma credencial existente é usada. A ingestão remota não é chamada. Não execute em modo Python otimizado que desative as asserções.

A página inclui schema_version, event_id, project_ref, run_ref, sequence, state, category e occurred_at. O esquema do consumidor também exige revision e public_ref. A revisão é 1 e a referência pública é nula. A ponte de P acrescenta alias, count e trust. Nenhuma rota desta identidade permite mudanças, decisões ou dados Git. O vínculo é a unidade de revogação. A leitura pode repetir uma página. A chave de ingestão é o par vínculo e event_id. Recuse o mesmo identificador com conteúdo diferente. Um cursor expirado exige revisão da posição. Nunca marque uma lacuna como entregue.
