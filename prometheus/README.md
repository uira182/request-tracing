# prometheus

Coleta metricas RED do OTel Collector via scraping HTTP a cada 5 segundos e as armazena em serie temporal. O Jaeger consulta o Prometheus para exibir o painel SPM.

---

## Arquivo de configuracao

**Arquivo**: `prometheus.yml`

```yaml
global:
  scrape_interval: 5s
  evaluation_interval: 5s

scrape_configs:
  - job_name: otel-collector-spanmetrics
    static_configs:
      - targets: ["otel-collector:8889"]
```

### Configuracoes globais

| Parametro           | Valor | Descricao                                           |
|---------------------|-------|-----------------------------------------------------|
| `scrape_interval`   | 5s    | Frequencia de coleta de metricas                    |
| `evaluation_interval`| 5s   | Frequencia de avaliacao de regras de alerta         |

### Job de scraping

**`otel-collector-spanmetrics`**:

- Target: `otel-collector:8889`
- O Prometheus faz `GET http://otel-collector:8889/metrics` a cada 5 segundos
- Coleta as metricas de span geradas pelo conector `spanmetrics` do OTel Collector

---

## Metricas coletadas

O OTel Collector expoe metricas derivadas dos spans com o prefixo `traces_span_metrics`:

| Metrica                                            | Tipo      | Descricao                              |
|----------------------------------------------------|-----------|----------------------------------------|
| `traces_span_metrics_calls_total`                  | Counter   | Total de chamadas por servico/operacao |
| `traces_span_metrics_duration_milliseconds_bucket` | Histogram | Distribuicao de latencia               |
| `traces_span_metrics_duration_milliseconds_count`  | Counter   | Contagem de amostras de duracao        |
| `traces_span_metrics_duration_milliseconds_sum`    | Counter   | Soma acumulada de duracao              |

### Labels disponiveis

As metricas tem labels que permitem filtrar e agregar:

- `service_name`: nome do servico (`auth-api`, `products-api`)
- `span_name`: nome da operacao (ex: `POST /login`, `GET /products`)
- `status_code`: codigo de status do span (`STATUS_CODE_OK`, `STATUS_CODE_ERROR`)

---

## Integracao com Jaeger SPM

O Jaeger e configurado para consultar o Prometheus via:

```yaml
METRICS_STORAGE_TYPE: prometheus
PROMETHEUS_SERVER_URL: http://prometheus:9090
PROMETHEUS_QUERY_SUPPORT_SPANMETRICS_CONNECTOR: "true"
PROMETHEUS_QUERY_NORMALIZE_CALLS: "true"
PROMETHEUS_QUERY_NORMALIZE_DURATION: "true"
```

- `PROMETHEUS_QUERY_NORMALIZE_CALLS` e `PROMETHEUS_QUERY_NORMALIZE_DURATION`: necessarios para o Jaeger normalizar as queries PromQL e encontrar as metricas com o namespace `traces_span_metrics`

---

## Imagem utilizada

`prom/prometheus:latest`

---

## Porta exposta

| Porta | Funcao                                     |
|-------|--------------------------------------------|
| 9090  | UI do Prometheus e endpoint de query PromQL|

---

## Acesso e verificacao

**UI do Prometheus**: http://localhost:9090

### Verificar metricas coletadas

Na UI, va em **Status > Targets** para confirmar que o job `otel-collector-spanmetrics` esta com status `UP`.

### Queries uteis

**Total de chamadas por servico e operacao**:
```promql
traces_span_metrics_calls_total
```

**Taxa de chamadas por segundo nos ultimos 5 minutos**:
```promql
rate(traces_span_metrics_calls_total[5m])
```

**Percentil 95 de latencia por operacao**:
```promql
histogram_quantile(0.95,
  rate(traces_span_metrics_duration_milliseconds_bucket[5m])
)
```

**Taxa de erros**:
```promql
rate(traces_span_metrics_calls_total{status_code="STATUS_CODE_ERROR"}[5m])
  /
rate(traces_span_metrics_calls_total[5m])
```

---

## Fluxo de dados

```
OTel Collector :8889/metrics
        |
        | HTTP scrape a cada 5s
        v
   Prometheus :9090
        |
        | PromQL query
        v
   Jaeger SPM Dashboard
```
