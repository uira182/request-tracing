from pymongo import MongoClient


def get_db():
    client = MongoClient("mongodb://localhost:27017")
    return client["saas_tracing_example"]


def main():
    db = get_db()
    users = list(db.users.find({}))
    products = list(db.products.find({}))
    print("Users:")
    for u in users:
        print(f"- {u.get('tenant_id')} {u.get('email')} {u.get('roles')}")
    print("Products:")
    for p in products:
        print(f"- {p.get('tenant_id')} {p.get('name')} {p.get('allowed_roles')}")


if __name__ == "__main__":
    main()

