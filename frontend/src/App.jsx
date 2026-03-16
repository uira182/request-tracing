import { useMemo, useState } from "react";

const initialSession = {
  accessToken: "",
  tenantId: "",
  userId: "",
  roles: []
};

function createTraceId() {
  if (window.crypto && window.crypto.randomUUID) {
    return window.crypto.randomUUID();
  }
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const rnd = (Math.random() * 16) | 0;
    const value = char === "x" ? rnd : (rnd & 0x3) | 0x8;
    return value.toString(16);
  });
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  return {
    ok: response.ok,
    status: response.status,
    data,
    traceId: response.headers.get("X-Trace-Id") || "",
    otelTraceId: response.headers.get("X-Otel-Trace-Id") || ""
  };
}

async function requestBlob(url, options) {
  const response = await fetch(url, options);
  const blob = await response.blob();
  return {
    ok: response.ok,
    status: response.status,
    blob,
    contentDisposition: response.headers.get("Content-Disposition") || "",
    traceId: response.headers.get("X-Trace-Id") || "",
    otelTraceId: response.headers.get("X-Otel-Trace-Id") || ""
  };
}

export default function App() {
  const [email, setEmail] = useState("user@tenant-a.com");
  const [password, setPassword] = useState("AdminTenantA123");
  const [session, setSession] = useState(initialSession);
  const [products, setProducts] = useState([]);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const [traceInfo, setTraceInfo] = useState({ traceId: "", otelTraceId: "" });

  const isAuthenticated = useMemo(() => Boolean(session.accessToken), [session.accessToken]);

  async function handleLogin(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setInfo("");
    const traceId = createTraceId();
    const result = await requestJson("/api/auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Trace-Id": traceId
      },
      body: JSON.stringify({ email, password })
    });
    setTraceInfo({ traceId: result.traceId || traceId, otelTraceId: result.otelTraceId });
    if (!result.ok) {
      setError("Falha no login. Verifique usuário e senha.");
      setLoading(false);
      return;
    }
    setSession({
      accessToken: result.data.access_token,
      tenantId: result.data.tenant_id,
      userId: result.data.user_id,
      roles: result.data.roles || []
    });
    setInfo("Login realizado com sucesso.");
    setLoading(false);
  }

  async function handleLoadProducts() {
    setLoading(true);
    setError("");
    setInfo("");
    const traceId = createTraceId();
    const result = await requestJson("/api/products/products", {
      method: "GET",
      headers: {
        Authorization: `Bearer ${session.accessToken}`,
        "X-Trace-Id": traceId
      }
    });
    setTraceInfo({ traceId: result.traceId || traceId, otelTraceId: result.otelTraceId });
    if (!result.ok) {
      setError("Falha ao carregar produtos.");
      setLoading(false);
      return;
    }
    setProducts(result.data.items || []);
    setInfo(`Produtos carregados: ${(result.data.items || []).length}`);
    setLoading(false);
  }

  async function handleDownload(product) {
    setLoading(true);
    setError("");
    setInfo("");
    const traceId = createTraceId();
    const result = await requestBlob(`/api/products/products/${product.id}/download`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${session.accessToken}`,
        "X-Trace-Id": traceId
      }
    });
    setTraceInfo({ traceId: result.traceId || traceId, otelTraceId: result.otelTraceId });
    if (!result.ok) {
      setError("Falha no download do produto.");
      setLoading(false);
      return;
    }
    const url = URL.createObjectURL(result.blob);
    const link = document.createElement("a");
    link.href = url;
    const fallbackName = `${product.name}.txt`;
    const fromHeader = result.contentDisposition.match(/filename=\"?([^\";]+)\"?/i);
    link.download = fromHeader ? fromHeader[1] : fallbackName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setInfo(`Download concluído: ${product.name}`);
    setLoading(false);
  }

  function handleLogout() {
    setSession(initialSession);
    setProducts([]);
    setInfo("");
    setError("");
  }

  return (
    <div className="app-shell">
      {!isAuthenticated ? (
        <main className="login-layout">
          <section className="login-card">
            <h1>Request Tracing SaaS</h1>
            <p className="subtitle">Acesso ao portal de produtos</p>
            <form onSubmit={handleLogin}>
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
              <label htmlFor="password">Senha</label>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
              <button type="submit" disabled={loading}>
                {loading ? "Entrando..." : "Entrar"}
              </button>
            </form>
            {error && <div className="alert error">{error}</div>}
            {info && <div className="alert info">{info}</div>}
          </section>
        </main>
      ) : (
        <main className="dashboard-layout">
          <header className="dashboard-header">
            <div>
              <h1>Dashboard de Produtos</h1>
              <p>
                Tenant: <strong>{session.tenantId}</strong> | Usuário: <strong>{session.userId}</strong>
              </p>
            </div>
            <div className="header-actions">
              <button className="secondary" onClick={handleLoadProducts} disabled={loading}>
                {loading ? "Carregando..." : "Atualizar produtos"}
              </button>
              <button className="ghost" onClick={handleLogout}>
                Sair
              </button>
            </div>
          </header>

          <section className="metrics-grid">
            <article className="metric-card">
              <span className="label">Total de produtos</span>
              <strong>{products.length}</strong>
            </article>
            <article className="metric-card">
              <span className="label">Roles</span>
              <strong>{session.roles.join(", ") || "-"}</strong>
            </article>
            <article className="metric-card">
              <span className="label">X-Trace-Id</span>
              <strong className="mono">{traceInfo.traceId || "-"}</strong>
            </article>
            <article className="metric-card">
              <span className="label">X-Otel-Trace-Id</span>
              <strong className="mono">{traceInfo.otelTraceId || "-"}</strong>
            </article>
          </section>

          <section className="products-card">
            <div className="products-header">
              <h2>Produtos disponíveis</h2>
            </div>
            {error && <div className="alert error">{error}</div>}
            {info && <div className="alert info">{info}</div>}
            <div className="products-list">
              {products.length === 0 ? (
                <div className="empty-state">Clique em Atualizar produtos para carregar os itens.</div>
              ) : (
                products.map((product) => (
                  <article key={product.id} className="product-item">
                    <div>
                      <h3>{product.name}</h3>
                      <p>{product.description}</p>
                    </div>
                    <button onClick={() => handleDownload(product)} disabled={loading}>
                      Download
                    </button>
                  </article>
                ))
              )}
            </div>
          </section>
        </main>
      )}
    </div>
  );
}

