import pytest
from unittest import mock

from email_tabs.tempmail_plus_tab import TempMailPlusTab


class TestTempMailPlusTabInit:
    def test_default_values(self):
        tab = TempMailPlusTab("user@test.com", "pin123")
        assert tab.email == "user@test.com"
        assert tab.epin == "pin123"
        assert tab.translator is None
        assert tab.polling_interval == 2
        assert tab.max_attempts == 10
        assert tab.current_attempt == 0

    def test_custom_polling_params(self):
        tab = TempMailPlusTab("u@t.com", "p", polling_interval=5, max_attempts=20)
        assert tab.polling_interval == 5
        assert tab.max_attempts == 20

    def test_base_url(self):
        tab = TempMailPlusTab("u@t.com", "p")
        assert tab.base_url == "https://tempmail.plus/api"

    def test_cookies_set(self):
        tab = TempMailPlusTab("user@example.com", "pin")
        assert tab.cookies == {"email": "user@example.com"}

    def test_cached_values_initially_none(self):
        tab = TempMailPlusTab("u@t.com", "p")
        assert tab._cached_mail_id is None
        assert tab._cached_verification_code is None


class TestGetVerificationCode:
    def test_returns_empty_when_no_code_cached(self):
        tab = TempMailPlusTab("u@t.com", "p")
        assert tab.get_verification_code() == ""

    def test_returns_cached_code(self):
        tab = TempMailPlusTab("u@t.com", "p")
        tab._cached_verification_code = "123456"
        assert tab.get_verification_code() == "123456"


class TestRefreshInbox:
    def test_refresh_inbox_does_not_raise(self):
        tab = TempMailPlusTab("u@t.com", "p")
        tab.refresh_inbox()


class TestExtractVerificationCode:
    def test_no_cached_mail_id_returns_empty(self):
        tab = TempMailPlusTab("u@t.com", "p")
        assert tab._extract_verification_code() == ""

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_extracts_code_from_cursor_email(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        tab._cached_mail_id = "12345"
        mock_response = mock.Mock()
        mock_response.json.return_value = {
            "result": True,
            "from_mail": "no-reply@cursor.sh",
            "text": "Your code is:\n\n789012\n\nPlease enter it.",
        }
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        result = tab._extract_verification_code()
        assert result == "789012"

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_ignores_non_cursor_email(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        tab._cached_mail_id = "12345"
        mock_response = mock.Mock()
        mock_response.json.return_value = {
            "result": True,
            "from_mail": "no-reply@other.com",
            "text": "Your code is:\n\n789012\n\n",
        }
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        result = tab._extract_verification_code()
        assert result == ""

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_returns_empty_on_no_result(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        tab._cached_mail_id = "12345"
        mock_response = mock.Mock()
        mock_response.json.return_value = {"result": False}
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        result = tab._extract_verification_code()
        assert result == ""


class TestCheckEmailOnce:
    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_returns_false_on_empty_mail_list(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        mock_response = mock.Mock()
        mock_response.json.return_value = {"result": True, "mail_list": []}
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        assert tab._check_email_once() is False

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_returns_false_on_no_result(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        mock_response = mock.Mock()
        mock_response.json.return_value = {"result": False}
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        assert tab._check_email_once() is False

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_returns_false_on_not_new_email(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        mock_response = mock.Mock()
        mock_response.json.return_value = {
            "result": True,
            "mail_list": [{"is_new": False, "mail_id": "123"}],
        }
        mock_response.raise_for_status = mock.Mock()
        mock_get.return_value = mock_response

        assert tab._check_email_once() is False

    @mock.patch("email_tabs.tempmail_plus_tab.requests.get")
    def test_returns_false_on_network_error(self, mock_get):
        tab = TempMailPlusTab("u@t.com", "p")
        mock_get.side_effect = Exception("Network error")
        assert tab._check_email_once() is False
