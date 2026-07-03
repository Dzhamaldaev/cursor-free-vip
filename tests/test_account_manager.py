import os
import tempfile

import pytest

from account_manager import AccountManager


@pytest.fixture
def tmp_accounts_file(tmp_path):
    """Create a temporary accounts file path."""
    return str(tmp_path / "cursor_accounts.txt")


@pytest.fixture
def manager(tmp_accounts_file):
    """Create an AccountManager with a temporary file."""
    mgr = AccountManager()
    mgr.accounts_file = tmp_accounts_file
    return mgr


class TestSaveAccountInfo:
    def test_creates_file(self, manager):
        result = manager.save_account_info("test@example.com", "pass123", "tok123", "1000")
        assert result is True
        assert os.path.exists(manager.accounts_file)

    def test_writes_email(self, manager):
        manager.save_account_info("user@test.com", "pwd", "token", "500")
        with open(manager.accounts_file, "r") as f:
            content = f.read()
        assert "Email: user@test.com" in content

    def test_writes_password(self, manager):
        manager.save_account_info("u@t.com", "secret_pwd", "tok", "100")
        with open(manager.accounts_file, "r") as f:
            content = f.read()
        assert "Password: secret_pwd" in content

    def test_writes_token(self, manager):
        manager.save_account_info("u@t.com", "pwd", "my_token_123", "100")
        with open(manager.accounts_file, "r") as f:
            content = f.read()
        assert "Token: my_token_123" in content

    def test_writes_usage(self, manager):
        manager.save_account_info("u@t.com", "pwd", "tok", "2000")
        with open(manager.accounts_file, "r") as f:
            content = f.read()
        assert "Usage Limit: 2000" in content

    def test_appends_multiple_accounts(self, manager):
        manager.save_account_info("first@test.com", "p1", "t1", "100")
        manager.save_account_info("second@test.com", "p2", "t2", "200")
        with open(manager.accounts_file, "r") as f:
            content = f.read()
        assert "first@test.com" in content
        assert "second@test.com" in content

    def test_returns_false_on_invalid_path(self):
        mgr = AccountManager()
        mgr.accounts_file = "/nonexistent/directory/file.txt"
        result = mgr.save_account_info("u@t.com", "p", "t", "100")
        assert result is False


class TestGetLastEmailDomain:
    def test_no_file_returns_none(self, manager):
        assert manager.get_last_email_domain() is None

    def test_empty_file_returns_none(self, manager):
        with open(manager.accounts_file, "w") as f:
            f.write("")
        assert manager.get_last_email_domain() is None

    def test_single_account(self, manager):
        manager.save_account_info("user@gmail.com", "p", "t", "100")
        assert manager.get_last_email_domain() == "gmail.com"

    def test_multiple_accounts_returns_last(self, manager):
        manager.save_account_info("first@gmail.com", "p", "t", "100")
        manager.save_account_info("second@outlook.com", "p", "t", "200")
        assert manager.get_last_email_domain() == "outlook.com"

    def test_no_email_line(self, manager):
        with open(manager.accounts_file, "w") as f:
            f.write("some random content\nno email here\n")
        assert manager.get_last_email_domain() is None


class TestSuggestEmail:
    def test_no_previous_domain_returns_none(self, manager):
        assert manager.suggest_email("John", "Doe") is None

    def test_generates_email_with_domain(self, manager):
        manager.save_account_info("prev@example.com", "p", "t", "100")
        result = manager.suggest_email("John", "Doe")
        assert result == "john.doe@example.com"

    def test_lowercase_names(self, manager):
        manager.save_account_info("prev@test.org", "p", "t", "100")
        result = manager.suggest_email("ALICE", "SMITH")
        assert result == "alice.smith@test.org"

    def test_uses_last_domain(self, manager):
        manager.save_account_info("a@first.com", "p", "t", "100")
        manager.save_account_info("b@second.com", "p", "t", "200")
        result = manager.suggest_email("Bob", "Jones")
        assert result == "bob.jones@second.com"
