import pytest

from app.domain.entities.user import User


@pytest.mark.unit
class TestUserFromDict:
    def test_populates_all_fields(self, sample_user_dict):
        user = User.from_dict(sample_user_dict)

        assert user.id == "507f1f77bcf86cd799439011"
        assert user.tenant_id == "tenant-a"
        assert user.email == "user@tenant-a.com"
        assert user.password_hash == "$2b$12$abc"
        assert user.roles == ["admin"]

    def test_converts_object_id_to_string(self, sample_user_dict):
        user = User.from_dict(sample_user_dict)
        assert isinstance(user.id, str)

    def test_empty_roles_defaults_to_empty_list(self, sample_user_dict):
        sample_user_dict.pop("roles")
        user = User.from_dict(sample_user_dict)
        assert user.roles == []

    def test_multiple_roles(self, sample_user_dict):
        sample_user_dict["roles"] = ["admin", "viewer", "editor"]
        user = User.from_dict(sample_user_dict)
        assert len(user.roles) == 3
        assert "admin" in user.roles


@pytest.mark.unit
class TestUserInit:
    def test_direct_instantiation(self):
        user = User(
            id="abc123",
            tenant_id="tenant-b",
            email="other@tenant-b.com",
            password_hash="hash",
            roles=["viewer"],
        )
        assert user.id == "abc123"
        assert user.tenant_id == "tenant-b"
        assert user.roles == ["viewer"]
