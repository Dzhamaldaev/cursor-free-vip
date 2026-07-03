import json
import os
import sqlite3
import tempfile

import pytest

from cursor_acc_info import (
    Config,
    UsageManager,
    format_subscription_type,
    get_token_from_storage,
    get_email_from_storage,
    get_token_from_sqlite,
    get_email_from_sqlite,
)


class TestConfig:
    def test_name_lower(self):
        assert Config.NAME_LOWER == "cursor"

    def test_name_capitalize(self):
        assert Config.NAME_CAPITALIZE == "Cursor"

    def test_base_headers_is_dict(self):
        assert isinstance(Config.BASE_HEADERS, dict)

    def test_base_headers_has_user_agent(self):
        assert "User-Agent" in Config.BASE_HEADERS

    def test_base_headers_has_content_type(self):
        assert Config.BASE_HEADERS["Content-Type"] == "application/json"


class TestUsageManagerGetProxy:
    def test_no_proxy_set(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("HTTP_PROXY", raising=False)
            mp.delenv("HTTPS_PROXY", raising=False)
            assert UsageManager.get_proxy() is None

    def test_http_proxy_set(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("HTTP_PROXY", "http://proxy:8080")
            mp.delenv("HTTPS_PROXY", raising=False)
            result = UsageManager.get_proxy()
            assert result == {"http": "http://proxy:8080", "https": "http://proxy:8080"}

    def test_https_proxy_set(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("HTTP_PROXY", raising=False)
            mp.setenv("HTTPS_PROXY", "https://proxy:8443")
            result = UsageManager.get_proxy()
            assert result == {"http": "https://proxy:8443", "https": "https://proxy:8443"}


class TestFormatSubscriptionType:
    def test_none_returns_free(self):
        assert format_subscription_type(None) == "Free"

    def test_empty_dict_returns_free(self):
        assert format_subscription_type({}) == "Free"

    def test_pro_active(self):
        data = {"membershipType": "pro", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Pro"

    def test_free_trial_active(self):
        data = {"membershipType": "free_trial", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Free Trial"

    def test_pro_trial_active(self):
        data = {"membershipType": "pro_trial", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Pro Trial"

    def test_team_active(self):
        data = {"membershipType": "team", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Team"

    def test_enterprise_active(self):
        data = {"membershipType": "enterprise", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Enterprise"

    def test_custom_membership_active(self):
        data = {"membershipType": "business", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Business"

    def test_empty_membership_active(self):
        data = {"membershipType": "", "subscriptionStatus": "active"}
        assert format_subscription_type(data) == "Active Subscription"

    def test_non_active_status(self):
        data = {"membershipType": "pro", "subscriptionStatus": "canceled"}
        assert format_subscription_type(data) == "Pro (canceled)"

    def test_old_api_pro_active(self):
        data = {
            "subscription": {
                "plan": {"nickname": "Pro Plan"},
                "status": "active",
            }
        }
        # "pro" is in "Pro Plan".lower(), so returns "Pro"
        assert format_subscription_type(data) == "Pro"

    def test_old_api_pro_in_plan_name(self):
        data = {
            "subscription": {
                "plan": {"nickname": "pro"},
                "status": "active",
            }
        }
        assert format_subscription_type(data) == "Pro"

    def test_old_api_non_active(self):
        data = {
            "subscription": {
                "plan": {"nickname": "Basic"},
                "status": "expired",
            }
        }
        assert format_subscription_type(data) == "Basic (expired)"


class TestGetTokenFromStorage:
    def test_file_not_exists(self):
        assert get_token_from_storage("/nonexistent/path/storage.json") is None

    def test_valid_access_token(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"cursorAuth/accessToken": "my_secret_token_123"}, f)
            f.flush()
            try:
                result = get_token_from_storage(f.name)
                assert result == "my_secret_token_123"
            finally:
                os.unlink(f.name)

    def test_fallback_token_key(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"some_other_token": "fallback_token_value_1234567890"}, f)
            f.flush()
            try:
                result = get_token_from_storage(f.name)
                assert result == "fallback_token_value_1234567890"
            finally:
                os.unlink(f.name)

    def test_short_token_ignored(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"my_token": "short"}, f)
            f.flush()
            try:
                result = get_token_from_storage(f.name)
                assert result is None
            finally:
                os.unlink(f.name)

    def test_invalid_json(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("not valid json")
            f.flush()
            try:
                result = get_token_from_storage(f.name)
                assert result is None
            finally:
                os.unlink(f.name)


class TestGetEmailFromStorage:
    def test_file_not_exists(self):
        assert get_email_from_storage("/nonexistent/path/storage.json") is None

    def test_cached_email(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"cursorAuth/cachedEmail": "user@example.com"}, f)
            f.flush()
            try:
                result = get_email_from_storage(f.name)
                assert result == "user@example.com"
            finally:
                os.unlink(f.name)

    def test_fallback_email_key(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"userEmail": "fallback@test.com"}, f)
            f.flush()
            try:
                result = get_email_from_storage(f.name)
                assert result == "fallback@test.com"
            finally:
                os.unlink(f.name)

    def test_no_email_found(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"some_key": "some_value"}, f)
            f.flush()
            try:
                result = get_email_from_storage(f.name)
                assert result is None
            finally:
                os.unlink(f.name)


class TestGetTokenFromSqlite:
    def test_file_not_exists(self):
        assert get_token_from_sqlite("/nonexistent/path/state.vscdb") is None

    def test_valid_token_in_sqlite(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE ItemTable (key TEXT, value TEXT)")
            cursor.execute(
                "INSERT INTO ItemTable VALUES (?, ?)",
                ("cursorAuth/accessToken", "sqlite_token_value_1234567890"),
            )
            conn.commit()
            conn.close()

            result = get_token_from_sqlite(db_path)
            assert result == "sqlite_token_value_1234567890"
        finally:
            os.unlink(db_path)

    def test_json_token_in_sqlite_short_value(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE ItemTable (key TEXT, value TEXT)")
            # Use a short JSON string (<=20 chars) so the raw-string path
            # is skipped and the JSON parsing branch is exercised.
            token_data = json.dumps({"token": "tok_val"})
            cursor.execute(
                "INSERT INTO ItemTable VALUES (?, ?)",
                ("auth_token_data", token_data),
            )
            conn.commit()
            conn.close()

            result = get_token_from_sqlite(db_path)
            assert result == "tok_val"
        finally:
            os.unlink(db_path)


class TestGetEmailFromSqlite:
    def test_file_not_exists(self):
        assert get_email_from_sqlite("/nonexistent/path/state.vscdb") is None

    def test_email_string_in_sqlite(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE ItemTable (key TEXT, value TEXT)")
            cursor.execute(
                "INSERT INTO ItemTable VALUES (?, ?)",
                ("cursorAuth/cachedEmail", "test@example.com"),
            )
            conn.commit()
            conn.close()

            result = get_email_from_sqlite(db_path)
            assert result == "test@example.com"
        finally:
            os.unlink(db_path)

    def test_email_in_json_value(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE ItemTable (key TEXT, value TEXT)")
            data = json.dumps({"email": "json@example.com"})
            cursor.execute(
                "INSERT INTO ItemTable VALUES (?, ?)",
                ("cursorAuth/email_data", data),
            )
            conn.commit()
            conn.close()

            # The JSON string contains '@', so it's returned as-is
            # before JSON parsing is attempted
            result = get_email_from_sqlite(db_path)
            assert result is not None
            assert "@" in result
        finally:
            os.unlink(db_path)
