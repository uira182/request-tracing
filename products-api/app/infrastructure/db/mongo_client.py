import os

from pymongo import MongoClient


def get_mongo_client() -> MongoClient:
    uri = os.getenv("MONGO_URI", "mongodb://mongo:27017")
    return MongoClient(uri)


def get_database():
    client = get_mongo_client()
    name = os.getenv("MONGO_DB", "saas_tracing_example")
    return client[name]

