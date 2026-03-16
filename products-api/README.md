# products-api

Lista produtos e serve downloads com RBAC row-level security, cache Redis e tracing distribuido.

---

## O que faz

Valida o JWT do request, extrai `tenant_id` e `roles`, e consulta produtos no MongoDB filtrando por `tenant_id` e `allowed_roles`. O resultado e cacheado no Redis por tenant e roles. Downloads sao servidos como arquivos `.txt`. Cada request e instrumentado com OpenTelemetry e tem `X-Trace-Id` gravado no span e `X-Otel-Trace-Id` retornado no response.

---

## Stack e dependencias

| Pacote                                  | Versao   | Uso                                       |
|-----------------------------------------|----------|-------------------------------------------|
| Python                                  | 3.13     | Linguagem base                            |
| fastapi                                 | 0.115.5  | Framework web ASGI                        |
| uvicorn[standard]                       | 0.32.0   | Servidor ASGI                             |
| pymongo                                 | 4.9.1    | Driver MongoDB                            |
| python-jose[cryptography]               | 3.3.0    | Validacao de tokens JWT HS256             |
| redis                                   | 5.2.1    | Cliente Redis para cache                  |
| setuptools                              | 75.8.2   | Compatibilidade com pkg_resources         |
| opentelemetry-api                       | 1.27.0   | API de tracing                            |
| opentelemetry-sdk                       | 1.27.0   | SDK de tracing                            |
| opentelemetry-exporter-otlp             | 1.27.0   | Exportador OTLP HTTP                      |
| opentelemetry-instrumentation-fastapi   | 0.48b0   | Auto-instrumentacao do FastAPI            |
| opentelemetry-instrumentation-pymongo   | 0.48b0   | Auto-instrumentacao do PyMongo            |

---

## Estrutura de diretorios

```
products-api/
  app/
    domain/
      entities/
        product.py                - Entidade Product (dataclass)
      repositories/
        product_repository.py     - Interface abstrata ProductRepository
      services/
        product_service.py        - Logica de listagem com cache
    infrastructure/
      db/
        mongo_client.py           - Conexao com MongoDB
        mongo_product_repository.py - Implementacao MongoDB de ProductRepository
      cache/
        redis_client.py           - Conexao com Redis
        product_cache.py          - Cache de listagem por tenant + roles
      security/
        auth_context.py           - Dataclass AuthContext (tenant_id, roles)
        token_validator.py        - Validacao JWT e extracao de AuthContext
      tracing/
        tracing_middleware.py     - Middleware HTTP: X-Trace-Id + X-Otel-Trace-Id
      observability/
        otel.py                   - Configuracao TracerProvider e instrumentacoes
    interfaces/
      controllers/
        product_controller.py     - Router FastAPI: /products e /products/{id}/download
      dto/
        product_dto.py            - ProductItem e ProductListResponse (Pydantic)
    main.py                       - Composicao da aplicacao FastAPI
  tests/
    conftest.py                   - Fixtures compartilhadas, token JWT valido, env vars
    unit/
      test_product_entity.py      - Product.from_dict, campos opcionais
      test_product_service.py     - Cache hit/miss, armazenamento, ProductNotFoundError
      test_product_cache.py       - Chave de cache, ordenacao de roles, get/set Redis
      test_token_validator.py     - JWT valido, expirado, assinatura errada, claims ausentes
      test_product_controller.py  - GET /products e download via TestClient com mocks
  Dockerfile
  requirements.txt
  requirements-test.txt
  pytest.ini
```

---

## Design

### Domain

`Product` e uma dataclass com `id`, `tenant_id`, `name`, `description`, `file_url` e `allowed_roles`. `ProductRepository` e uma ABC com `list_by_tenant_and_roles(tenant_id, roles) -> List[Product]`. `ProductService` recebe repositorio e cache por injecao e consulta o cache antes do banco.

### RBAC e row-level security

A query ao MongoDB aplica o filtro diretamente:

```python
{
    "tenant_id": auth_context.tenant_id,
    "allowed_roles": {"$in": auth_context.roles}
}
```

Nenhuma filtragem adicional em Python — a seguranca esta na query.

### Cache

`ProductCache` armazena no Redis com chave `products:{tenant_id}:{roles_sorted}` e TTL configuravel via `CACHE_TTL_SECONDS`. Em cache hit o MongoDB nao e consultado.

`TokenValidator` decodifica o JWT com `python-jose` usando a mesma `AUTH_SECRET_KEY` da `auth-api` e retorna `AuthContext(tenant_id, roles)` ou lanca `HTTPException 401`.

---

## Endpoints

### GET /products

Lista os produtos do tenant autenticado permitidos pelos roles do usuario.

**Request**

```http
GET /products HTTP/1.1
Authorization: Bearer <jwt>
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
```

**Response 200**

```http
HTTP/1.1 200 OK
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
X-Otel-Trace-Id: 4bf92f3577b34da6a3ce929d0e0e4736

{
  "items": [
    {"id": "...", "name": "Produto A1", "description": "Produto 1 do tenant A"},
    ...
  ]
}
```

**Response 401**

Token ausente, invalido ou expirado.

### GET /products/{product_id}/download

Retorna o conteudo simulado de um produto como arquivo `.txt` para download.

**Request**

```http
GET /products/abc123/download HTTP/1.1
Authorization: Bearer <jwt>
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
```

**Response 200**

```http
HTTP/1.1 200 OK
Content-Disposition: attachment; filename="produto-abc123.txt"
Content-Type: text/plain
X-Otel-Trace-Id: 4bf92f3577b34da6a3ce929d0e0e4736

Conteudo simulado do produto abc123
```

**Response 401** / **Response 404**

Token invalido ou produto nao encontrado para o tenant/roles do usuario.

---

## Cache Redis

O comportamento do cache no endpoint `GET /products`:

```
Chave: products:{tenant_id}:{role1,role2,...}
Valor: JSON serializado da lista de produtos
TTL:   CACHE_TTL_SECONDS (default: 30)
```

- **Cache hit**: resposta retornada diretamente do Redis sem consultar o MongoDB
- **Cache miss**: MongoDB consultado, resultado armazenado no Redis com TTL

O cache e seguro para multi-tenancy porque a chave inclui o `tenant_id`. Usuarios de tenants diferentes nunca compartilham a mesma chave de cache.

---

## Variaveis de ambiente

| Variavel                    | Valor padrao (docker-compose)     | Descricao                           |
|-----------------------------|-----------------------------------|-------------------------------------|
| MONGO_URI                   | mongodb://mongo:27017             | URI de conexao com MongoDB          |
| MONGO_DB                    | saas_tracing_example              | Nome do banco de dados              |
| AUTH_SECRET_KEY             | super-secret-key-change-me        | Chave de validacao JWT              |
| REDIS_URL                   | redis://redis:6379/0              | URI de conexao com Redis            |
| CACHE_TTL_SECONDS           | 30                                | TTL do cache em segundos            |
| OTEL_SERVICE_NAME           | products-api                      | Nome do servico no Jaeger           |
| OTEL_EXPORTER_OTLP_ENDPOINT | http://otel-collector:4318        | Destino dos spans                   |
| OTEL_TRACES_EXPORTER        | otlp                              | Exportador de traces                |

---

## Como rodar isolado

```bash
pip install -r requirements.txt
export MONGO_URI=mongodb://localhost:27017
export MONGO_DB=saas_tracing_example
export AUTH_SECRET_KEY=qualquer-chave
export REDIS_URL=redis://localhost:6379/0
export CACHE_TTL_SECONDS=30
export OTEL_SERVICE_NAME=products-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
uvicorn app.main:app --host 0.0.0.0 --port 8002
```

---

## Testes

48 testes unitarios. Rodam sem Docker, banco ou Redis.

```bash
pip install -r requirements.txt -r requirements-test.txt
pytest tests/ -v
```

| Suite                      | Cobertura                                                        |
|----------------------------|------------------------------------------------------------------|
| `test_product_entity.py`   | `Product.from_dict`, campos opcionais, conversao de ID           |
| `test_product_service.py`  | Cache hit/miss, armazenamento no Redis, `ProductNotFoundError`   |
| `test_product_cache.py`    | Chave de cache, deduplicacao e ordenacao de roles, TTL           |
| `test_token_validator.py`  | JWT valido, expirado, assinatura errada, claims ausentes         |
| `test_product_controller.py` | `GET /products` e download: 200/401/404, headers de tracing   |

---

## Tracing no Jaeger

- Busque por **Service**: `products-api`
- Cole o `X-Otel-Trace-Id` do response no campo **Trace ID** do Jaeger
- Use a tag `x_trace_id=<uuid>` para encontrar todas as chamadas de um mesmo fluxo, incluindo o login na `auth-api`
