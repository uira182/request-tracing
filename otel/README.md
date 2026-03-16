# otel

Hub de telemetria do ambiente. Recebe spans das APIs via OTLP HTTP, encaminha para o Jaeger e gera metricas RED via `spanmetrics` expostas para o Prometheus.

---

## Arquivo de configuracao

**Arquivo**: `otel-collector-config.yaml`

```yaml
receivers:
  otlp:
    protocols:
      http:
        endpoint: 0.0.0.0:4318

connectors:
  spanmetrics:
    namespace: traces_span_metrics

processors:
  batch:

exporters:
  otlphttp/jaeger:
    endpoint: http://jaeger:4318
  prometheus:
    endpoint: 0.0.0.0:8889

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/jaeger, spanmetrics]
    metrics/spanmetrics:
      receivers: [spanmetrics]
      exporters: [prometheus]
```

---

## Componentes da configuracao

### Receivers (Receptores)

**`otlp`**: recebe dados de telemetria no protocolo OTLP (OpenTelemetry Protocol).

- `protocols.http`: escuta na porta `4318` em todas as interfaces
- As APIs enviam spans para `http://otel-collector:4318` via `OTLPSpanExporter`

### Connectors (Conectores)

**`spanmetrics`**: transforma spans de tracing em metricas.

- Gera metricas de contagem de chamadas e distribuicao de latencia
- `namespace: traces_span_metrics`: prefixo das metricas geradas
- Metricas resultantes:
  - `traces_span_metrics_calls_total` (contador de chamadas por servico/operacao/status)
  - `traces_span_metrics_duration_milliseconds_bucket` (histograma de latencia)

O namespace `traces_span_metrics` e obrigatorio para compatibilidade com o Jaeger SPM. O Jaeger consulta metricas com esse prefixo exato.

### Processors (Processadores)

**`batch`**: agrupa spans antes de exportar para reduzir o numero de chamadas de rede. Usa configuracoes padrao (timeout 200ms, max 512 spans por batch).

### Exporters (Exportadores)

**`otlphttp/jaeger`**: encaminha traces para o Jaeger.

- `endpoint: http://jaeger:4318`: porta OTLP HTTP do Jaeger
- Usa HTTP em vez de gRPC para evitar problemas de compatibilidade de protocolo

**`prometheus`**: expoe metricas para scraping.

- `endpoint: 0.0.0.0:8889`: Prometheus coleta em `http://otel-collector:8889/metrics`

### Service / Pipelines

Define o fluxo de dados:

**Pipeline `traces`**:
```
OTLP HTTP -> batch processor -> Jaeger (traces) + spanmetrics (entrada de metricas)
```

**Pipeline `metrics/spanmetrics`**:
```
spanmetrics (saida de metricas) -> Prometheus exporter
```

---

## Fluxo de dados

```
auth-api ──────┐
               ├──► OTel Collector :4318 ──► Jaeger :4318 (traces)
products-api ──┘         │
                          └──► spanmetrics ──► Prometheus :8889 (metricas RED)
```

---

## Imagem utilizada

`otel/opentelemetry-collector-contrib:0.110.0`

A versao `-contrib` inclui o conector `spanmetrics` que nao esta disponivel na imagem base `otel/opentelemetry-collector`. A versao e fixada em `0.110.0` para garantir estabilidade e reproducibilidade.

---

## Portas expostas

| Porta | Protocolo | Funcao                                    |
|-------|-----------|-------------------------------------------|
| 4318  | HTTP      | Receptor OTLP (input das APIs)            |
| 8889  | HTTP      | Endpoint de metricas para o Prometheus    |

---

## Verificacao de funcionamento

Com o ambiente rodando, verifique se o Collector esta recebendo e exportando:

**Metricas disponiveis no endpoint Prometheus**:
```bash
curl http://localhost:8889/metrics | grep traces_span_metrics
```

Deve retornar linhas como:
```
traces_span_metrics_calls_total{...service_name="auth-api"...} 42
traces_span_metrics_calls_total{...service_name="products-api"...} 120
```

**Logs do container**:
```bash
docker logs otel-collector
```

Procure por mensagens de `Everything is ready.` na inicializacao e ausencia de erros de exportacao.
