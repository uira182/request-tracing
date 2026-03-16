# request-tracing

Ambiente SaaS multi-tenant com request tracing distribuido, duas APIs Python, frontend React e stack completa de observabilidade. Tudo sobe com um comando via Docker Compose.

Projeto publico — clone, use e contribua.

---

## Sumario

- [O que tem aqui](#o-que-tem-aqui)
- [Arquitetura](#arquitetura)
- [Stack](#stack)
- [Como funciona o tracing](#como-funciona-o-tracing)
- [Identificadores](#identificadores)
- [Fluxo de uma requisicao](#fluxo-de-uma-requisicao)
- [Estrutura do repositorio](#estrutura-do-repositorio)
- [Como rodar](#como-rodar)
- [Dados de acesso](#dados-de-acesso)
- [Jaeger](#jaeger)
- [Prometheus e SPM](#prometheus-e-spm)
- [Contribuindo](#contribuindo)

---

## O que tem aqui

Dois servicos Python com FastAPI rodando em Docker:

- **auth-api**: recebe email, senha e tenant, valida no MongoDB, devolve JWT
- **products-api**: valida JWT, filtra produtos por tenant e roles no banco, usa Redis como cache

Frontend React com Vite que faz login, lista produtos e permite download, exibindo os trace IDs de cada chamada para consulta no Jaeger.

Stack de observabilidade completa: OpenTelemetry Collector coletando spans das APIs, Jaeger exibindo as traces, Prometheus armazenando metricas RED derivadas dos spans para o painel SPM do Jaeger.

O banco MongoDB e inicializado com seed automatico ao subir: 1 tenant, 1 usuario, 20 produtos. O `down.bat` limpa tudo incluindo volumes; o `up.bat` reconstroi do zero.

---

## Arquitetura

```mermaid
graph TD
    Browser["Browser (React Frontend :3000)"]

    subgraph APIs
        AuthAPI["auth-api :8001\nPython / FastAPI"]
        ProductsAPI["products-api :8002\nPython / FastAPI"]
    end

    subgraph Storage
        Mongo["MongoDB :27017\nsaas_tracing_example"]
        Redis["Redis :6379\ncache de produtos"]
    end

    subgraph Observabilidade
        OtelCollector["OTel Collector :4318\nhub de telemetria"]
        Jaeger["Jaeger :16686\ntraces + SPM UI"]
        Prometheus["Prometheus :9090\nmetricas RED"]
    end

    Browser -->|POST /api/auth/login| AuthAPI
    Browser -->|GET /api/products/products| ProductsAPI
    Browser -->|GET /api/products/products/:id/download| ProductsAPI

    AuthAPI --> Mongo
    ProductsAPI --> Mongo
    ProductsAPI --> Redis

    AuthAPI -->|OTLP HTTP| OtelCollector
    ProductsAPI -->|OTLP HTTP| OtelCollector

    OtelCollector -->|traces OTLP HTTP| Jaeger
    OtelCollector -->|spanmetrics :8889| Prometheus

    Prometheus -->|query SPM| Jaeger
```

### Comunicacao entre containers

| Origem         | Destino        | Protocolo   | Porta |
|----------------|----------------|-------------|-------|
| auth-api       | mongo          | MongoDB     | 27017 |
| products-api   | mongo          | MongoDB     | 27017 |
| products-api   | redis          | Redis RESP  | 6379  |
| auth-api       | otel-collector | OTLP HTTP   | 4318  |
| products-api   | otel-collector | OTLP HTTP   | 4318  |
| otel-collector | jaeger         | OTLP HTTP   | 4318  |
| prometheus     | otel-collector | HTTP scrape | 8889  |
| jaeger         | prometheus     | HTTP query  | 9090  |

---

## Stack

| Componente              | Versao                                       | Funcao                                         |
|-------------------------|----------------------------------------------|------------------------------------------------|
| auth-api                | Python 3.13 slim + FastAPI 0.115.5           | Autenticacao, emissao de JWT                   |
| products-api            | Python 3.13 slim + FastAPI 0.115.5           | Listagem e download de produtos, RBAC          |
| frontend                | Node 20 + React 18 + Vite 5 + SCSS           | Interface web SPA                              |
| MongoDB                 | mongo:7                                      | Banco multi-tenant (users, products)           |
| Redis                   | redis:7-alpine                               | Cache de listagem por tenant + roles           |
| OpenTelemetry Collector | otel/opentelemetry-collector-contrib:0.110.0 | Recebe OTLP, encaminha traces, gera spanmetrics|
| Jaeger                  | jaegertracing/all-in-one:latest              | Visualizacao de traces e SPM                   |
| Prometheus              | prom/prometheus:latest                       | Metricas RED em serie temporal                 |

### Dependencias Python

**auth-api**

| Pacote                                | Versao  |
|---------------------------------------|---------|
| fastapi                               | 0.115.5 |
| uvicorn[standard]                     | 0.32.0  |
| pymongo                               | 4.9.1   |
| python-jose[cryptography]             | 3.3.0   |
| bcrypt                                | 4.2.1   |
| email-validator                       | 2.2.0   |
| opentelemetry-api/sdk/exporter-otlp   | 1.27.0  |
| opentelemetry-instrumentation-fastapi | 0.48b0  |
| opentelemetry-instrumentation-pymongo | 0.48b0  |

**products-api** — mesmas dependencias acima, mais `redis==5.2.1`.

---

## Como funciona o tracing

Cada API e instrumentada com OpenTelemetry. O `FastAPIInstrumentor` e o `PyMongoInstrumentor` criam spans automaticamente para cada request HTTP e cada operacao no banco. Os spans sao exportados via OTLP HTTP para o OTel Collector, que os encaminha ao Jaeger.

Alem dos spans automaticos, um middleware customizado em cada API:

- Le o header `X-Trace-Id` do request (ou gera um UUID se ausente)
- Grava esse valor como atributo `x_trace_id` no span atual
- Adiciona `X-Otel-Trace-Id` no response com o trace ID interno do OpenTelemetry em hex 32 chars
- Define o status do span como OK ou ERROR conforme o status HTTP

O OTel Collector tambem processa os spans com o conector `spanmetrics`, gerando metricas RED que o Prometheus coleta a cada 5 segundos. O Jaeger consulta essas metricas para o painel Monitor (SPM).

### DDD nas APIs

```
app/
  domain/           - entidades e interfaces (sem dependencias externas)
  infrastructure/   - banco, cache, seguranca, tracing, observabilidade
  interfaces/       - controllers e DTOs HTTP
  main.py           - composicao da aplicacao
```

### Multi-tenancy e RBAC

Cada documento no MongoDB tem `tenant_id`. O token JWT carrega `tenant_id` e `roles` do usuario. A `products-api` filtra produtos por `tenant_id` e por `allowed_roles: {$in: roles}` direto na query — nenhuma filtragem adicional em Python.

### Cache Redis

A listagem de produtos e cacheada no Redis com a chave `products:{tenant_id}:{roles_sorted}` e TTL de 30 segundos. Em cache hit, o MongoDB nao e consultado.

### Metricas e percentis

O painel SPM do Jaeger exibe P50, P75 e P95 de latencia por operacao:

- **P50**: metade das requisicoes ficou abaixo desse valor
- **P75**: tres quartos ficaram abaixo
- **P95**: apenas 5% foi mais lento — o indicador tipico de SLA

---

## Identificadores

| Identificador     | Tipo       | Origem             | Onde aparece                          |
|-------------------|------------|--------------------|---------------------------------------|
| `tenant_id`       | Negocio    | Cadastro do cliente| JWT, MongoDB, queries                 |
| `X-Trace-Id`      | Correlacao | Cliente HTTP       | Header request e response, span tag   |
| `X-Otel-Trace-Id` | Tecnico    | SDK OpenTelemetry  | Header response, campo Trace ID Jaeger|

**`tenant_id`** isola dados entre clientes. Um usuario de `tenant-a` nunca acessa produtos de `tenant-b`.

**`X-Trace-Id`** e gerado pelo frontend (ou script de teste) a cada fluxo. O mesmo UUID vai no login e na consulta de produtos, permitindo correlacionar ambas as chamadas por tag no Jaeger ou por filtro nos logs.

**`X-Otel-Trace-Id`** vem no response e serve para abrir a trace tecnica exata no Jaeger com um clique.

### Headers HTTP

| Direcao  | Header            | Conteudo                                  |
|----------|-------------------|-------------------------------------------|
| Request  | `Authorization`   | `Bearer <jwt>`                            |
| Request  | `X-Trace-Id`      | UUID v4 de correlacao                     |
| Response | `X-Trace-Id`      | Mesmo UUID do request                     |
| Response | `X-Otel-Trace-Id` | Trace ID OpenTelemetry (hex 32 chars)     |

---

## Fluxo de uma requisicao

```mermaid
sequenceDiagram
    participant F as Frontend
    participant A as auth-api
    participant P as products-api
    participant M as MongoDB
    participant R as Redis
    participant O as OTel Collector
    participant J as Jaeger

    F->>F: gera X-Trace-Id (UUID)
    F->>A: POST /login + X-Trace-Id
    A->>M: busca usuario por email + tenant
    M-->>A: usuario encontrado
    A->>A: verifica bcrypt, gera JWT
    A->>O: span com x_trace_id
    O->>J: encaminha trace
    A-->>F: 200 token + X-Otel-Trace-Id

    F->>P: GET /products + Authorization + X-Trace-Id
    P->>P: valida JWT, extrai tenant_id + roles
    P->>R: busca cache
    alt cache miss
        P->>M: query por tenant_id + allowed_roles
        M-->>P: produtos
        P->>R: armazena cache (TTL 30s)
    end
    P->>O: span com x_trace_id
    O->>J: encaminha trace
    P-->>F: 200 items + X-Otel-Trace-Id
```

---

## Estrutura do repositorio

```
request-tracing/
  auth-api/
    app/
      domain/        - User, UserRepository, AuthService
      infrastructure/- MongoUserRepository, bcrypt, JWT, TracingMiddleware, OTel
      interfaces/    - AuthController, DTOs
      main.py
    tests/
      unit/          - 39 testes unitarios (entidade, servico, senha, token, controller)
    Dockerfile
    requirements.txt
    requirements-test.txt
    pytest.ini
    README.md

  products-api/
    app/
      domain/        - Product, ProductRepository, ProductService
      infrastructure/- MongoProductRepository, Redis cache, JWT validator,
                       TracingMiddleware, OTel
      interfaces/    - ProductController, DTOs
      main.py
    tests/
      unit/          - 48 testes unitarios (entidade, servico, cache, validator, controller)
    Dockerfile
    requirements.txt
    requirements-test.txt
    pytest.ini
    README.md

  frontend/
    src/
      App.jsx        - login, dashboard, trace IDs
      main.jsx
      styles/main.scss
    Dockerfile
    package.json
    vite.config.js
    README.md

  mongo/
    init/01-init.js  - seed: 1 tenant, 1 usuario, 20 produtos
    README.md

  otel/
    otel-collector-config.yaml
    README.md

  prometheus/
    prometheus.yml
    README.md

  test/
    test_seed_data.py
    test_auth_api_login.py
    test_products_api.py
    test_e2e_flow.py
    test_jaeger_tracing.py
    generate_traffic_5min.py
    warmup_after_up.py
    requirements.txt
    README.md

  docs/
    explicacao-identificadores-tracing.md

  docker-compose.yml
  up.bat
  down.bat
  run-tests.bat
  .gitignore
  README.md
```

---

## Como rodar

### Requisitos

- Docker Desktop rodando
- Python 3.x local (para os scripts de teste)
- `pip install -r test/requirements.txt`

### Subir

```bat
up.bat
```

Sobe MongoDB, Redis, Prometheus, Jaeger, OTel Collector, auth-api, products-api e frontend nessa ordem. Apos subir, executa `test/warmup_after_up.py` que aguarda as APIs ficarem prontas, gera trafego inicial e confirma que os servicos aparecem no Jaeger.

### Derrubar e limpar

```bat
down.bat
```

Remove containers, volumes, imagens e redes. O proximo `up.bat` reconstroi tudo do zero com dados frescos.

### Portas

| Servico        | URL                        |
|----------------|----------------------------|
| Frontend       | http://localhost:3000      |
| auth-api       | http://localhost:8001      |
| products-api   | http://localhost:8002      |
| Jaeger         | http://localhost:16686     |
| Prometheus     | http://localhost:9090      |
| MongoDB        | localhost:27017            |
| Redis          | localhost:6379             |
| OTel Collector | localhost:4318 / 8889      |

### Gerar trafego

```bash
python test/generate_traffic_5min.py
```

Roda por 5 minutos fazendo login, listagem e download com `X-Trace-Id` aleatorios. Util para popular o Jaeger antes de analisar o SPM.

### Testes unitarios (sem Docker)

Cada API tem testes unitarios proprios que rodam sem banco, Redis ou OTel. Nenhuma dependencia externa e necessaria.

```bat
run-tests.bat
```

Ou por API:

```bash
cd auth-api
pip install -r requirements.txt -r requirements-test.txt
pytest tests/ -v
```

```bash
cd products-api
pip install -r requirements.txt -r requirements-test.txt
pytest tests/ -v
```

### Testes de integracao e E2E (requer Docker)

Exigem o ambiente Docker rodando via `up.bat`.

```bash
cd test
pip install -r requirements.txt
pytest -v
```

O `run-tests.bat` roda os tres conjuntos em sequencia: unitarios da auth-api, unitarios da products-api e integracao.

---

## Dados de acesso

| Campo         | Valor               |
|---------------|---------------------|
| tenant_id     | `tenant-a`          |
| email         | `user@tenant-a.com` |
| senha         | `AdminTenantA123`   |
| roles         | `["admin"]`         |
| produtos      | 20 (Produto A1–A20) |

---

## Jaeger

Acesse http://localhost:16686

**Buscar por servico**: selecione `auth-api` ou `products-api` em Service, escolha a operacao e clique Find Traces.

**Buscar por X-Otel-Trace-Id**: copie o valor do header `X-Otel-Trace-Id` de qualquer response e cole no campo Trace ID do Jaeger.

**Buscar por X-Trace-Id**: em Search > Tags use `x_trace_id=<uuid>`. Isso encontra todas as traces de um mesmo fluxo entre servicos.

Dentro de uma trace voce ve a linha do tempo dos spans, latencia de cada operacao, tags (incluindo `x_trace_id`, metodo HTTP, status) e spans filhos do PyMongo para operacoes no banco.

---

## Prometheus e SPM

**Prometheus**: http://localhost:9090

Queries uteis:
```promql
traces_span_metrics_calls_total
traces_span_metrics_duration_milliseconds_bucket
```

**SPM no Jaeger**: abra http://localhost:16686, clique em Monitor, selecione o servico. Voce ve Request Rate, Error Rate e Duration (P50, P75, P95) por operacao. Se estiver vazio, rode `generate_traffic_5min.py` e aguarde alguns segundos.

---

## Contribuindo

1. Fork o repositorio
2. Crie uma branch: `git checkout -b feature/nome`
3. Rode os testes unitarios antes de abrir PR: `run-tests.bat` (ou `pytest tests/ -v` em cada API)
4. Abra o Pull Request descrevendo o que mudou e por que

Melhorias possiveis:
- Persistencia de traces com Elasticsearch (hoje e in-memory no Jaeger)
- Segundo tenant para exercitar o isolamento multi-tenant
- Propagacao de `traceparent` W3C do frontend para traces ponta a ponta no Jaeger
- Dashboard Grafana conectado ao Prometheus
- Rate limiting e circuit breaker nas APIs
