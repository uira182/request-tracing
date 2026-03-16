from typing import Optional

from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.db.mongo_client import get_database


class MongoUserRepository(UserRepository):
    def __init__(self) -> None:
        self.db = get_database()
        self.collection = self.db["users"]

    def find_by_email(self, email: str) -> Optional[User]:
        doc = self.collection.find_one({"email": email})
        if not doc:
            return None
        return User.from_dict(doc)

