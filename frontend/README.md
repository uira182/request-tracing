# frontend

SPA React com login, dashboard de produtos, download e exibicao dos trace IDs para consulta no Jaeger.

---

## O que faz

Tela de login com email, senha e tenant. Apos autenticacao, exibe o dashboard com os produtos do usuario e botao de download para cada um. Gera um `X-Trace-Id` (UUID v4) por sessao, envia em todos os requests e exibe os valores de `X-Trace-Id` e `X-Otel-Trace-Id` retornados pelas APIs.

---

## Stack e dependencias

| Pacote              | Versao   | Uso                                  |
|---------------------|----------|--------------------------------------|
| React               | 18.3.1   | Biblioteca de UI                     |
| React DOM           | 18.3.1   | Renderizacao no browser              |
| Vite                | 5.4.10   | Bundler e servidor de desenvolvimento|
| @vitejs/plugin-react| 4.3.4    | Suporte JSX no Vite                  |
| Sass                | 1.83.0   | Preprocessador CSS (SCSS)            |
| Node                | 20       | Ambiente de build                    |

---

## Estrutura de arquivos

```
frontend/
  src/
    App.jsx             - Componente principal: login, dashboard, produtos
    main.jsx            - Entry point React
    styles/
      main.scss         - Estilos globais com variaveis, layout e componentes
  index.html            - Template HTML raiz
  package.json          - Dependencias e scripts NPM
  vite.config.js        - Configuracao Vite com proxy para as APIs
  Dockerfile            - Build multi-stage: Node build + Node serve
  .dockerignore         - Exclui node_modules e build do contexto Docker
```

---

## Proxy Vite

O Vite e configurado com proxy para evitar CORS durante o desenvolvimento e no container:

| Prefixo URL        | Destino no container  | Rota real                      |
|--------------------|-----------------------|--------------------------------|
| `/api/auth/*`      | `http://auth-api:8000`| Reescreve removendo `/api/auth`|
| `/api/products/*`  | `http://products-api:8000`| Reescreve removendo `/api/products`|

Exemplo de chamada no frontend:

```javascript
fetch("/api/auth/login", { method: "POST", body: ... })
// Vite proxy encaminha para: http://auth-api:8000/login
```

---

## Fluxo de tracing no frontend

O frontend gera um `X-Trace-Id` por sessao ou por acao e o inclui em todos os requests:

```javascript
const traceId = crypto.randomUUID();

// Login
fetch("/api/auth/login", {
  headers: { "X-Trace-Id": traceId, "Content-Type": "application/json" },
  body: JSON.stringify({ email, password, tenant_id })
})

// Produtos
fetch("/api/products/products", {
  headers: { "X-Trace-Id": traceId, "Authorization": `Bearer ${token}` }
})
```

O response de cada chamada retorna:

- `X-Trace-Id`: confirmacao do UUID enviado
- `X-Otel-Trace-Id`: ID tecnico do OpenTelemetry para busca no Jaeger

O dashboard exibe ambos os valores para o usuario consultar diretamente no Jaeger.

---

## Design e estilo

O frontend usa fonte Google `Inter` e paleta minimalista baseada em branco e preto com acentos de cor:

- Fundo branco puro `#ffffff`
- Texto principal preto `#0a0a0a`
- Cor de destaque azul `#2563eb`
- Bordas e separadores cinza claro `#e5e7eb`
- Dashboard centralizada, responsiva e com max-width

O SCSS em `src/styles/main.scss` usa variaveis CSS para facilitar customizacao de tema.

---

## Como rodar localmente (sem Docker)

Requer Node 20 e as APIs rodando localmente ou no Docker.

```bash
npm install
npm run dev
```

O servidor de desenvolvimento sobe em `http://localhost:3000`.

Para apontar para as APIs locais, defina as variaveis de ambiente antes do `npm run dev`:

```bash
VITE_AUTH_API_URL=http://localhost:8001 VITE_PRODUCTS_API_URL=http://localhost:8002 npm run dev
```

---

## Como rodar no Docker

O `docker-compose.yml` na raiz do projeto cuida do build e da execucao:

```bash
docker-compose up -d frontend
```

A imagem e construida em dois estagios:

1. `builder`: instala dependencias e executa `vite build`
2. Imagem final: executa `vite preview` servindo os arquivos buildados

---

## Variaveis de ambiente

| Variavel               | Valor padrao (docker-compose)  | Descricao                         |
|------------------------|--------------------------------|-----------------------------------|
| VITE_AUTH_API_URL      | http://auth-api:8000           | URL da auth-api (usada no proxy)  |
| VITE_PRODUCTS_API_URL  | http://products-api:8000       | URL da products-api (usada no proxy)|

---

## Tracing no Jaeger

O `X-Trace-Id` gerado no frontend e o mesmo enviado para `auth-api` e `products-api`. Use a tag `x_trace_id=<uuid>` no Jaeger para encontrar os spans dos dois servicos no mesmo fluxo. O `X-Otel-Trace-Id` exibido no dashboard abre a trace tecnica exata no Jaeger diretamente pelo campo Trace ID.
