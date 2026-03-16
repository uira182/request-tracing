import pytest

from app.infrastructure.security.password_service import PasswordService


@pytest.fixture
def svc():
    return PasswordService()


@pytest.mark.unit
class TestPasswordServiceHash:
    def test_hash_returns_string(self, svc):
        result = svc.hash("mypassword")
        assert isinstance(result, str)

    def test_hash_starts_with_bcrypt_prefix(self, svc):
        result = svc.hash("mypassword")
        assert result.startswith("$2b$")

    def test_different_calls_produce_different_hashes(self, svc):
        h1 = svc.hash("mypassword")
        h2 = svc.hash("mypassword")
        assert h1 != h2


@pytest.mark.unit
class TestPasswordServiceVerify:
    def test_verify_returns_true_for_correct_password(self, svc):
        hashed = svc.hash("correct-password")
        assert svc.verify("correct-password", hashed) is True

    def test_verify_returns_false_for_wrong_password(self, svc):
        hashed = svc.hash("correct-password")
        assert svc.verify("wrong-password", hashed) is False

    def test_verify_returns_false_for_empty_string(self, svc):
        hashed = svc.hash("correct-password")
        assert svc.verify("", hashed) is False

    def test_roundtrip_with_special_characters(self, svc):
        password = "P@ssw0rd!#$%"
        hashed = svc.hash(password)
        assert svc.verify(password, hashed) is True

    def test_roundtrip_with_long_password(self, svc):
        password = "a" * 64
        hashed = svc.hash(password)
        assert svc.verify(password, hashed) is True
