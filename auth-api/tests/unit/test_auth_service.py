from unittest.mock import MagicMock

import pytest

from app.domain.entities.user import User
from app.domain.services.auth_service import AuthService, InvalidCredentialsError


def _make_user(roles=None):
    return User(
        id="user-id-1",
        tenant_id="tenant-a",
        email="user@tenant-a.com",
        password_hash="$2b$12$hashed",
        roles=roles or ["admin"],
    )


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def mock_password_service():
    return MagicMock()


@pytest.fixture
def mock_token_service():
    svc = MagicMock()
    svc.create_access_token.return_value = "mocked.jwt.token"
    return svc


@pytest.fixture
def auth_service(mock_repo, mock_password_service, mock_token_service):
    return AuthService(mock_repo, mock_password_service, mock_token_service)


@pytest.mark.unit
class TestAuthServiceAuthenticate:
    def test_returns_token_and_user_on_success(
        self, auth_service, mock_repo, mock_password_service
    ):
        user = _make_user()
        mock_repo.find_by_email.return_value = user
        mock_password_service.verify.return_value = True

        token, returned_user = auth_service.authenticate("user@tenant-a.com", "AdminTenantA123")

        assert token == "mocked.jwt.token"
        assert returned_user is user

    def test_raises_when_user_not_found(self, auth_service, mock_repo):
        mock_repo.find_by_email.return_value = None

        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("nope@tenant-a.com", "any")

    def test_raises_when_password_wrong(
        self, auth_service, mock_repo, mock_password_service
    ):
        mock_repo.find_by_email.return_value = _make_user()
        mock_password_service.verify.return_value = False

        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("user@tenant-a.com", "wrong-password")

    def test_calls_token_service_with_correct_args(
        self, auth_service, mock_repo, mock_password_service, mock_token_service
    ):
        user = _make_user(roles=["admin", "viewer"])
        mock_repo.find_by_email.return_value = user
        mock_password_service.verify.return_value = True

        auth_service.authenticate("user@tenant-a.com", "AdminTenantA123")

        mock_token_service.create_access_token.assert_called_once_with(
            subject="user-id-1",
            tenant_id="tenant-a",
            roles=["admin", "viewer"],
        )

    def test_does_not_call_token_service_when_password_wrong(
        self, auth_service, mock_repo, mock_password_service, mock_token_service
    ):
        mock_repo.find_by_email.return_value = _make_user()
        mock_password_service.verify.return_value = False

        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("user@tenant-a.com", "wrong")

        mock_token_service.create_access_token.assert_not_called()

    def test_find_by_email_called_with_provided_email(
        self, auth_service, mock_repo, mock_password_service
    ):
        mock_repo.find_by_email.return_value = None

        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("specific@email.com", "any")

        mock_repo.find_by_email.assert_called_once_with("specific@email.com")
