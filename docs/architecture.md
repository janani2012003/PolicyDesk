# Architecture: PolicyDesk 1.0

Style: modular monolith with ports and adapters, plus one background worker.

## Context (C4 level 1)
```mermaid
flowchart LR
  E[Employee] --> P[PolicyDesk]
  S[Support agent] --> P
  A[Administrator] --> P
  P --> M[Model provider: Gemini or OpenAI-style API]
  T[AI assistant using MCP] --> P
  O[Monitoring] --> P
```

## Containers (C4 level 2)
```mermaid
flowchart LR
  B[Browser: React] -->|HTTPS JSON| API[Web app: Starlette]
  API --> DB[(SQLite: documents, chunks, tickets, logs)]
  W[Worker] --> DB
  API -->|masked question + allowed passages| LLM[Model API]
  API --> ML[Ticket model file]
  PR[Prometheus] -->|/metrics| API
```

## The answer path
1. Check sign-in, rate limit and input size.
2. Mask personal details. Block known attacks.
3. Load only chunks the user may read. Rank by keywords and vectors.
4. Nothing relevant: say so, with no model call.
5. Cache, then budget, then model (timeout, retry, circuit breaker).
6. Check citations. Record tokens, cost and latency.

## Trust boundaries
Browser to server. Server to model provider. Document text into the prompt (untrusted).

## Ten times the load: change in this order
| Step | Trigger | Change |
| --- | --- | --- |
| 1 | Search above 100 ms or 5,000 chunks | PostgreSQL with pgvector, or Qdrant; index instead of scan |
| 2 | Need a second server | Move data to PostgreSQL; limiter and cache to Redis |
| 3 | Model calls in flight near the thread limit | Async model client, more instances behind a load balancer |
| 4 | Large uploads | Object storage and a managed queue |
| 5 | Many teams changing code | Split a service out only along a clear domain boundary |


