from pymongo import MongoClient


def get_db():
    client = MongoClient("mongodb://localhost:27017")
    return client["saas_tracing_example"]


def test_mongo_connection():
    db = get_db()
    result = db.command("ping")
    assert result.get("ok") == 1.0


def test_users_seeded():
    db = get_db()
    count = db.users.count_documents({})
    assert count == 1
    user = db.users.find_one({})
    assert user["tenant_id"] == "tenant-a"
    assert user["email"] == "user@tenant-a.com"
    assert "admin" in user["roles"]


def test_products_seeded():
    db = get_db()
    count = db.products.count_documents({})
    assert count == 20
    sample = db.products.find_one({"name": "Produto A1"})
    assert sample is not None
    assert sample["tenant_id"] == "tenant-a"
    assert "admin" in sample["allowed_roles"]

