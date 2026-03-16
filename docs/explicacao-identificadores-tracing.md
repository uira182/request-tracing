# Identificadores no sistema distribuido

## tenant_id

Identifica o cliente dentro do modelo SaaS multi-tenant. Presente em cada documento do MongoDB (`users.tenant_id`, `products.tenant_id`) e no payload do JWT. Todas as queries filtram por `tenant_id`, isolando dados entre clientes no banco sem precisar de bancos separados.

Nao muda por requisicao. E fixo para o cliente enquanto ele existir no sistema.

## X-Trace-Id

UUID gerado pelo frontend (ou pelo cliente da API) a cada fluxo. Enviado no header do request e devolvido no response. As APIs gravam esse valor como atributo `x_trace_id` no span OpenTelemetry, tornando possivel buscar no Jaeger todas as chamadas de um mesmo fluxo — mesmo que login e listagem de produtos sejam traces tecnicas separadas.

Use o mesmo `X-Trace-Id` no login e na consulta de produtos para correlacionar ambas as chamadas pela tag `x_trace_id=<uuid>` no Jaeger.

## X-Otel-Trace-Id

Trace ID interno gerado pelo SDK OpenTelemetry para cada chamada HTTP. Retornado no header do response. Serve para abrir a trace exata no Jaeger usando o campo **Trace ID** — sem precisar navegar pela lista de servicos.

Nao e enviado no request. Aparece apenas no response.

## Resumo

| Identificador     | Quem gera          | Onde vai              | Para que serve                          |
|-------------------|--------------------|-----------------------|-----------------------------------------|
| `tenant_id`       | Cadastro do cliente| JWT + MongoDB         | Isolamento de dados por cliente         |
| `X-Trace-Id`      | Cliente HTTP       | Header request e response + span tag | Correlacao funcional entre servicos |
| `X-Otel-Trace-Id` | SDK OpenTelemetry  | Header response       | Busca direta da trace no Jaeger         |

## Headers HTTP

**Request:**
```
Authorization: Bearer <jwt>
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
```

**Response:**
```
X-Trace-Id: 3f2e1a4b-7c8d-4e9f-a0b1-2c3d4e5f6789
X-Otel-Trace-Id: 4bf92f3577b34da6a3ce929d0e0e4736
```

## Como rastrear no Jaeger

**Por X-Otel-Trace-Id** — mais direto:
1. Copie o valor de `X-Otel-Trace-Id` do response
2. Abra http://localhost:16686
3. Cole no campo **Trace ID**

**Por X-Trace-Id** — para correlacionar entre servicos:
1. Use um UUID fixo como `X-Trace-Id` no login e na consulta de produtos
2. No Jaeger, pesquise por tag `x_trace_id=<uuid>`
3. As traces de `auth-api` e `products-api` aparecem juntas nos resultados
