# auth-api

Valida credenciais de usuarios, emite tokens JWT e propaga identificadores de tracing para o Jaeger.

---

## O que faz

Recebe email, senha e `tenant_id`, valida no MongoDB com bcrypt, e devolve um JWT assinado com `tenant_id` e `roles`. Cada request gera spans OpenTelemetry automaticos via FastAPI e PyMongo. O `X-Trace-Id` do request e gravado como atributo `x_trace_id` no span e o `X-Otel-Trace-Id` e retornado no response.

---

## Stack e dependencias

| Pacote                                  | Versao   | Uso                                      |
|-----------------------------------------|----------|------------------------------------------|
| Python                                  | 3.13     | Linguagem base                           |
| fastapi                                 | 0.115.5  | Framework web ASGI                       |
| uvicorn[standard]                       | 0.32.0   | Servidor ASGI                            |
| pymongo                                 | 4.9.1    | Driver MongoDB                           |
| python-jose[cryptography]               | 3.3.0    | Geracao e validacao de tokens JWT HS256  |
| bcrypt                                  | 4.2.1    | Verificacao de senha com hash bcrypt     |
| email-validator                         | 2.2.0    | Validacao de campo email no DTO          |
| setuptools                              | 75.8.2   | Compatibilidade com pkg_resources        |
| opentelemetry-api                       | 1.27.0   | API de tracing                           |
| opentelemetry-sdk                       | 1.27.0   | SDK de tracing                           |
| opentelemetry-exporter-otlp             | 1.27.0   | Exportador OTLP HTTP                     |
| opentelemetry-instrumentation-fastapi   | 0.48b0   | Auto-instrumentacao do FastAPI           |
| opentelemetry-instrumentation-pymongo   | 0.48b0   | Auto-instrumentacao do PyMongo           |

---

## Estrutura de diretorios

```
auth-api/
  app/
    domain/
      entities/
        user.py               - Entidade User (dataclass)
      repositories/
        user_repository.py    - Interface abstrata UserRepository
      services/
        auth_service.py       - Logica de autenticacao
    infrastructure/
      db/
        mongo_client.py       - Conexao com MongoDB
        mongo_user_repository.py - Implementacao MongoDB de UserRepository
      security/
        password_service.py   - bcrypt.checkpw e bcrypt.hashpw
        token_service.py      - Geracao de JWT com python-jose
      tracing/
        tracing_middleware.py - Middleware HTTP: X-Trace-Id + X-Otel-Trace-Id
      observability/
        otel.py               - Configuracao TracerProvider e instrumentacoes
    interfaces/
      controllers/
        auth_controller.py    - Router FastAPI com POST /login
      dto/
        auth_dto.py           - LoginRequest e LoginResponse (Pydantic)
    main.py                   - Composicao da aplicacao FastAPI
  tests/
    conftest.py               - Fixtures compartilhadas e env vars de teste
    unit/
      test_user_entity.py     - User.from_dict, atributos, roles
      test_auth_service.py    - AuthService.authenticate: sucesso e falhas
      test_password_service.py- bcrypt hash, verify, roundtrip
      test_token_service.py   - JWT gerado, claims, expiracao
      test_auth_controller.py - POST /login via TestClient com mocks
  Dockerfile
  requirements.txt
  requirements-test.txt
  pytest.ini
```

---

## Design

### Domain

`User` e uma dataclass com `id`, `tenant_id`, `email`, `password_hash` e `roles`, sem dependencias externas. `UserRepository` e uma ABC com o metodo `find_by_email(tenant_id, email) -> Optional[User]`. `AuthService` recebe o repositorio por injecao e implementa `authenticate(email, password, tenant_id) -> Tuple[str, User]`.

### Infrastructure

`MongoUserRepository` consulta a colecao `users` filtrando por `tenant_id` e `email`. `PasswordService` usa `bcrypt.checkpw` para verificar a senha. `TokenService` gera JWT HS256 via `python-jose` com `tenant_id`, `email`, `roles` e expiracao configuravel.

### Tracing Middleware

`TracingMiddleware` e um `BaseHTTPMiddleware` que:

1. Le ou gera o `X-Trace-Id` do request
2. Obtem o span ativo e grava `span.set_attribute("x_trace_id", trace_id)`
3. Adiciona `X-Otel-Trace-Id` (trace ID do OTel em hex 32 chars) no response
4. Define status do span como `OK` ou `ERROR` pelo status HTTP

---

## Endpoints

### POST /login

Autentica um usuario e retorna um token JWT.

**Request**

```http
POST /login HTTP/1.1
Content-Type: application/json
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789

{
  "email": "user@tenant-a.com",
  "password": "AdminTenantA123",
  "tenant_id": "tenant-a"
}
```

**Response 200**

```http
HTTP/1.1 200 OK
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
X-Otel-Trace-Id: 4bf92f3577b34da6a3ce929d0e0e4736

{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

**Response 401**

Credenciais invalidas.

**Response 422**

Payload malformado (email invalido, campo ausente).

---

## Variaveis de ambiente

| Variavel                     | Valor padrao (docker-compose)            | Descricao                           |
|------------------------------|------------------------------------------|-------------------------------------|
| MONGO_URI                    | mongodb://mongo:27017                    | URI de conexao com MongoDB          |
| MONGO_DB                     | saas_tracing_example                     | Nome do banco de dados              |
| AUTH_SECRET_KEY              | super-secret-key-change-me               | Chave de assinatura JWT             |
| AUTH_TOKEN_EXPIRES_MINUTES   | 60                                       | Tempo de expiracao do token         |
| OTEL_SERVICE_NAME            | auth-api                                 | Nome do servico no Jaeger           |
| OTEL_EXPORTER_OTLP_ENDPOINT  | http://otel-collector:4318               | Destino dos spans                   |
| OTEL_TRACES_EXPORTER         | otlp                                     | Exportador de traces                |

---

## Como rodar isolado

Para rodar a `auth-api` fora do Docker Compose:

```bash
pip install -r requirements.txt
export MONGO_URI=mongodb://localhost:27017
export MONGO_DB=saas_tracing_example
export AUTH_SECRET_KEY=qualquer-chave
export AUTH_TOKEN_EXPIRES_MINUTES=60
export OTEL_SERVICE_NAME=auth-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

---

## Testes

39 testes unitarios. Rodam sem Docker, banco ou Redis.

```bash
pip install -r requirements.txt -r requirements-test.txt
pytest tests/ -v
```

| Suite                    | Cobertura                                                   |
|--------------------------|-------------------------------------------------------------|
| `test_user_entity.py`    | `User.from_dict`, campos, conversao de ID, roles            |
| `test_auth_service.py`   | Sucesso, usuario nao encontrado, senha errada, args JWT     |
| `test_password_service.py` | Hash bcrypt, verify correto e errado, roundtrip           |
| `test_token_service.py`  | JWT gerado, claims `sub`/`tenant_id`/`roles`/`exp`/`iat`   |
| `test_auth_controller.py`| `POST /login`: 200/401/422, headers `X-Trace-Id` e OTel    |

---

## Tracing no Jaeger

- Busque por **Service**: `auth-api`
- Cole o `X-Otel-Trace-Id` do response no campo **Trace ID** do Jaeger
- Use a tag `x_trace_id=<uuid>` para correlacionar com chamadas da `products-api` no mesmo fluxo
