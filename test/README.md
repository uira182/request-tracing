# test

Testes de integracao e E2E e scripts utilitarios. Cobrem banco de dados, APIs, fluxo ponta a ponta e tracing no Jaeger. Todos exigem o ambiente Docker rodando.

Os testes unitarios (sem Docker) ficam em `auth-api/tests/` e `products-api/tests/`.

---

## Pre-requisitos

Python 3.x instalado localmente com as dependencias do diretorio:

```bash
cd test
pip install -r requirements.txt
```

### requirements.txt

| Pacote    | Versao  | Uso                                            |
|-----------|---------|------------------------------------------------|
| pymongo   | 4.9.1   | Conexao direta com o MongoDB para validacao    |
| pytest    | 8.3.3   | Framework de testes automatizados              |
| requests  | 2.32.3  | HTTP client para chamadas as APIs e ao Jaeger  |

---

## Como rodar os testes

Com o ambiente Docker rodando (`up.bat`):

```bash
cd test
pytest -v
```

Para rodar um arquivo especifico:

```bash
pytest test_seed_data.py -v
pytest test_auth_api_login.py -v
pytest test_products_api.py -v
pytest test_e2e_flow.py -v
pytest test_jaeger_tracing.py -v
```

Para rodar todos os testes do projeto (unitarios + integracao) de uma vez, use o script na raiz:

```bat
run-tests.bat
```

---

## Arquivos de teste

### `test_e2e_flow.py`

Suite de testes ponta a ponta cobrindo o fluxo completo do sistema. Usa fixtures com escopo de modulo para evitar logins redundantes.

**Testes inclusos**:

| Classe / Teste                               | Descricao                                                              |
|----------------------------------------------|------------------------------------------------------------------------|
| `TestAuthLogin`                              | 10 cenarios: login valido, senhas erradas, 422, trace IDs unicos       |
| `TestProductsList`                           | 7 cenarios: sem token, token invalido, 20 items, cache, OTel IDs       |
| `TestProductDownload`                        | 8 cenarios: download, 404, content-disposition, parametrize por indice |
| `TestFullRequestFlow`                        | 3 cenarios de fluxo completo:                                          |
| `test_complete_flow_with_shared_trace_id`    | Login → lista → download com o mesmo `X-Trace-Id` nos tres responses  |
| `test_each_request_gets_unique_otel_trace_id`| OTel trace IDs distintos mesmo compartilhando o `X-Trace-Id`          |
| `test_concurrent_requests_do_not_mix_trace_ids` | 8 requests paralelos sem mistura de trace IDs                      |

---

### `test_mongo_connection.py`

Script de inspecao manual do banco. Nao e um teste pytest; e executado diretamente para visualizar dados.

```bash
python test_mongo_connection.py
```

Imprime todos os usuarios e produtos da colecao `saas_tracing_example`.

---

### `test_seed_data.py`

Valida a conexao com o MongoDB e os dados de seed.

**Testes inclusos**:

| Teste                       | Descricao                                                  |
|-----------------------------|------------------------------------------------------------|
| `test_mongo_ping`           | Confirma que o MongoDB responde ao comando `ping`          |
| `test_user_seed`            | Verifica 1 usuario com tenant-a, email e role admin        |
| `test_products_seed`        | Verifica 20 produtos do tenant-a com allowed_roles admin   |

---

### `test_auth_api_login.py`

Valida o endpoint `POST /login` da `auth-api`.

**Testes inclusos**:

| Teste                         | Descricao                                                      |
|-------------------------------|----------------------------------------------------------------|
| `test_login_success`          | Login com credenciais validas retorna 200 e access_token       |
| `test_login_invalid_password` | Senha errada retorna 401                                       |
| `test_login_invalid_email`    | Email inexistente retorna 401                                  |
| `test_trace_id_propagated`    | Header X-Trace-Id enviado e retornado no response              |
| `test_otel_trace_id_present`  | Header X-Otel-Trace-Id presente no response (hex 32 chars)     |

Todos os testes HTTP geram um `X-Trace-Id` com `uuid.uuid4()` e validam sua propagacao.

---

### `test_products_api.py`

Valida os endpoints `GET /products` e `GET /products/{id}/download` da `products-api`.

**Testes inclusos**:

| Teste                          | Descricao                                                       |
|--------------------------------|-----------------------------------------------------------------|
| `test_products_requires_auth`  | Requisicao sem token retorna 401 ou 403                        |
| `test_list_products`           | Token valido retorna 20 produtos                               |
| `test_download_product`        | Download retorna Content-Disposition attachment e conteudo     |
| `test_trace_id_propagated`     | Header X-Trace-Id propagado em /products e /download           |
| `test_otel_trace_id_present`   | Header X-Otel-Trace-Id presente em /products e /download       |

---

### `test_jaeger_tracing.py`

Valida a integracao ponta a ponta com o Jaeger. Confirma que os traces gerados pelas APIs chegam ao Jaeger e contem os atributos esperados.

**Testes inclusos**:

| Teste                          | Descricao                                                                    |
|--------------------------------|------------------------------------------------------------------------------|
| `test_trace_in_jaeger_by_id`   | Dispara login, pega X-Otel-Trace-Id, busca a trace no Jaeger por esse ID    |
| `test_trace_tag_x_trace_id`    | Busca no Jaeger por tag `x_trace_id=<uuid>` e confirma que o span existe    |

Esses testes usam polling com timeout para aguardar o Jaeger indexar os dados antes de falhar.

---

## Scripts utilitarios

### `generate_traffic_5min.py`

Gera trafego continuo por 5 minutos para popular o Jaeger com dados reais e exercitar o painel SPM do Prometheus/Jaeger.

```bash
python generate_traffic_5min.py
```

**Comportamento**:

- Faz login na `auth-api` (e renova o token com probabilidade de 5% por iteracao)
- Lista produtos na `products-api` (e atualiza o cache local com probabilidade de 20%)
- Faz download de um produto aleatorio com probabilidade de 60%
- Usa `X-Trace-Id` novo a cada iteracao (UUID v4)
- Aguarda entre 50ms e 200ms entre iteracoes para simular carga realista
- Imprime progresso a cada 25 iteracoes: `elapsed_s`, `remaining_s`, `ok`, `fail`

**Caso de uso**: rodar antes de analisar o painel Monitor do Jaeger para garantir dados suficientes para calculo de P50/P75/P95.

---

### `warmup_after_up.py`

Inicializa o ambiente automaticamente apos `docker-compose up`. E executado pelo `up.bat`.

```bash
python warmup_after_up.py
```

**Etapas executadas**:

1. Aguarda a `auth-api` responder (`POST /login` com status < 500), com timeout de 120s
2. Aguarda a `products-api` responder (`GET /products` com status < 500), com timeout de 120s
3. Gera 8 ciclos de login + listagem de produtos para popular o Jaeger com trafego inicial
4. Aguarda `auth-api` e `products-api` aparecerem em `GET http://localhost:16686/api/services`, com timeout de 120s

**Codigos de saida**:

| Codigo | Significado                                                            |
|--------|------------------------------------------------------------------------|
| 0      | Sucesso completo: APIs prontas e services visiveis no Jaeger           |
| 1      | Timeout: APIs nao ficaram prontas no tempo esperado                    |
| 2      | Parcial: APIs prontas, mas services ainda nao visiveis no Jaeger       |

O Jaeger usa armazenamento em memoria. Apos reiniciar o container os services somem ate que novos traces cheguem. O warmup gera esse trafego automaticamente, garantindo que `auth-api` e `products-api` aparecem imediatamente no Jaeger.

---

## Correlacao de testes com Jaeger

Os testes em `test_auth_api_login.py`, `test_products_api.py` e `test_jaeger_tracing.py` geram `X-Trace-Id` dinamicamente via `uuid.uuid4()`. Para acompanhar manualmente no Jaeger durante a execucao:

1. Rode os testes com saida verbose:

```bash
pytest test_jaeger_tracing.py -v -s
```

2. Observe o `X-Otel-Trace-Id` impresso na saida do teste

3. Cole no campo **Trace ID** do Jaeger UI (http://localhost:16686)

Alternativamente, use o script de 5 minutos que imprime progresso e simultaneamente popula o Jaeger com muitas traces pesquisaveis.
