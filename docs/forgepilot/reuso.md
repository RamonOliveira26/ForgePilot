# Componentes de AgentForge

Fonte de leitura [825b40f](https://github.com/RamonOliveira26/AgenteForge/tree/825b40f92aee63d41d99c61d1cee2f154a497e84). Sem dependência em runtime. Revisar novos SHAs antes de atualizar.

| Origem | Decisão | Prova |
|---|---|---|
| scripts/tracking.py read, atomic, lock | adaptados em ledger.py com raiz explícita, stdlib | teste de exclusão e interrupção |
| scripts/quality.py run | contrato de saída, sem laboratório Docker | scripts/check.py |
| packages/models/base.py Usage | adaptar contadores opcionais | teste de uso parcial |
| evals/benchmark.py schedule | adaptar AB/BA, sem Ollama | teste de pares |
| scripts/check_runtime.py | reaproveitar cenários, sem PostgreSQL | teste de retomada |
