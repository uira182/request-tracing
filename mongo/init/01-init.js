db = db.getSiblingDB("saas_tracing_example");

db.users.createIndex({ tenant_id: 1, email: 1 }, { unique: true });
db.products.createIndex({ tenant_id: 1 });

db.users.deleteMany({});
db.products.deleteMany({});

db.users.insertMany([
  {
    tenant_id: "tenant-a",
    email: "user@tenant-a.com",
    password_hash: "$2b$12$iSRnSOiqit5W2s5PArrSoOHV38Iwp5srpPd0XMGZmsLE.Blyq8VYW",
    roles: ["admin"]
  }
]);

const products = [];
for (let i = 1; i <= 20; i++) {
  products.push({
    tenant_id: "tenant-a",
    name: `Produto A${i}`,
    description: `Produto ${i} do tenant A`,
    file_url: `http://files.local/tenant-a/produto-a${i}.txt`,
    allowed_roles: ["admin"]
  });
}

db.products.insertMany(products);

