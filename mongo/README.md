# mongo

Banco de dados principal do ambiente. Duas colecoes: `users` com credenciais e tenant, `products` com controle de acesso por roles. O seed em `init/01-init.js` roda automaticamente ao criar o container e popula 1 usuario e 20 produtos para `tenant-a`.

---

## Banco de dados

**Nome**: `saas_tracing_example`

---

## Colecao `users`

### Estrutura de documento

```json
{
  "_id": ObjectId,
  "tenant_id": "tenant-a",
  "email": "user@tenant-a.com",
  "password_hash": "$2b$12$...",
  "roles": ["admin"]
}
```

### Campos

| Campo           | Tipo     | Descricao                                          |
|-----------------|----------|----------------------------------------------------|
| `_id`           | ObjectId | Identificador unico gerado pelo MongoDB            |
| `tenant_id`     | string   | Identificador do cliente/organizacao               |
| `email`         | string   | Email do usuario (unico por tenant)                |
| `password_hash` | string   | Hash bcrypt da senha (12 rounds)                   |
| `roles`         | array    | Lista de roles do usuario (ex: `["admin"]`)        |

### Indices

```javascript
db.users.createIndex({ tenant_id: 1, email: 1 }, { unique: true });
```

O indice composto garante unicidade de email por tenant e acelera o lookup de autenticacao.

---

## Colecao `products`

### Estrutura de documento

```json
{
  "_id": ObjectId,
  "tenant_id": "tenant-a",
  "name": "Produto A1",
  "description": "Produto 1 do tenant A",
  "file_url": "http://files.local/tenant-a/produto-a1.txt",
  "allowed_roles": ["admin"]
}
```

### Campos

| Campo           | Tipo     | Descricao                                             |
|-----------------|----------|-------------------------------------------------------|
| `_id`           | ObjectId | Identificador unico gerado pelo MongoDB               |
| `tenant_id`     | string   | Identificador do cliente que possui o produto         |
| `name`          | string   | Nome do produto                                       |
| `description`   | string   | Descricao do produto                                  |
| `file_url`      | string   | URL simulada do arquivo do produto                    |
| `allowed_roles` | array    | Roles que tem permissao para ver e baixar o produto   |

### Indices

```javascript
db.products.createIndex({ tenant_id: 1 });
```

Acelera a query de listagem por tenant na `products-api`.

---

## Script de seed

**Arquivo**: `init/01-init.js`

O MongoDB executa todos os arquivos `.js` em `/docker-entrypoint-initdb.d/` na primeira inicializacao. O `docker-compose.yml` monta `./mongo/init` nesse diretorio. O script seleciona o banco `saas_tracing_example`, cria os indices, limpa as colecoes e insere 1 usuario e 20 produtos para `tenant-a`.

### Dados inseridos

**Usuario**

| Campo           | Valor                                                     |
|-----------------|-----------------------------------------------------------|
| tenant_id       | `tenant-a`                                                |
| email           | `user@tenant-a.com`                                       |
| password_hash   | bcrypt de `AdminTenantA123` com 12 rounds                 |
| roles           | `["admin"]`                                               |

**Produtos**

20 produtos no padrao `Produto A1` a `Produto A20`, todos com:

| Campo          | Valor                                    |
|----------------|------------------------------------------|
| tenant_id      | `tenant-a`                               |
| allowed_roles  | `["admin"]`                              |
| file_url       | `http://files.local/tenant-a/produto-aX.txt` |

---

## Reiniciando

`docker-compose down -v` remove o volume `mongo_data`. Na proxima subida o seed roda novamente, sempre com exatamente 1 usuario e 20 produtos. O `deleteMany({})` antes do `insertMany` garante idempotencia caso o volume exista.

---

## Acesso direto ao banco

Com o container rodando, voce pode acessar o MongoDB diretamente:

```bash
docker exec -it mongo mongosh saas_tracing_example
```

Comandos uteis dentro do shell:

```javascript
db.users.find().pretty()
db.products.find().pretty()
db.products.countDocuments({ tenant_id: "tenant-a" })
```

Ou via driver Python usando o script de conexao:

```bash
python test/test_mongo_connection.py
```
