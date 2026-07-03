import os
import sys
import platform
from unittest import mock

import pytest

from utils import (
    get_user_documents_path,
    get_default_driver_path,
    get_default_chrome_driver_path,
    get_default_edge_driver_path,
    get_default_firefox_driver_path,
    get_default_brave_driver_path,
    get_default_browser_path,
    get_linux_cursor_path,
    get_random_wait_time,
)


class TestGetUserDocumentsPath:
    def test_returns_string(self):
        result = get_user_documents_path()
        assert isinstance(result, str)

    @mock.patch("platform.system", return_value="Linux")
    def test_linux_returns_home_documents(self, _):
        result = get_user_documents_path()
        assert result == os.path.expanduser("~/Documents")

    @mock.patch("platform.system", return_value="Darwin")
    def test_macos_returns_home_documents(self, _):
        result = get_user_documents_path()
        assert result == os.path.expanduser("~/Documents")


class TestGetDefaultDriverPath:
    def test_chrome_driver_path(self):
        result = get_default_driver_path("chrome")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_edge_driver_path(self):
        result = get_default_driver_path("edge")
        assert isinstance(result, str)

    def test_firefox_driver_path(self):
        result = get_default_driver_path("firefox")
        assert isinstance(result, str)

    def test_brave_uses_chrome_driver(self):
        brave = get_default_driver_path("brave")
        chrome = get_default_driver_path("chrome")
        assert brave == chrome

    def test_unknown_browser_falls_back_to_chrome(self):
        unknown = get_default_driver_path("nonexistent")
        chrome = get_default_driver_path("chrome")
        assert unknown == chrome

    def test_case_insensitive(self):
        upper = get_default_driver_path("CHROME")
        lower = get_default_driver_path("chrome")
        assert upper == lower


class TestGetDefaultChromeDriverPath:
    @mock.patch("sys.platform", "linux")
    def test_linux_path(self):
        assert get_default_chrome_driver_path() == "/usr/local/bin/chromedriver"

    @mock.patch("sys.platform", "darwin")
    def test_macos_path(self):
        result = get_default_chrome_driver_path()
        assert result.endswith("drivers/chromedriver")

    @mock.patch("sys.platform", "win32")
    def test_windows_path(self):
        result = get_default_chrome_driver_path()
        assert result.endswith("drivers\\chromedriver.exe") or result.endswith("drivers/chromedriver.exe")


class TestGetDefaultEdgeDriverPath:
    @mock.patch("sys.platform", "linux")
    def test_linux_path(self):
        assert get_default_edge_driver_path() == "/usr/local/bin/msedgedriver"

    @mock.patch("sys.platform", "darwin")
    def test_macos_path(self):
        result = get_default_edge_driver_path()
        assert result.endswith("drivers/msedgedriver")


class TestGetDefaultFirefoxDriverPath:
    @mock.patch("sys.platform", "linux")
    def test_linux_path(self):
        assert get_default_firefox_driver_path() == "/usr/local/bin/geckodriver"


class TestGetDefaultBraveDriverPath:
    def test_returns_chrome_driver(self):
        assert get_default_brave_driver_path() == get_default_chrome_driver_path()


class TestGetDefaultBrowserPath:
    @mock.patch("sys.platform", "darwin")
    def test_macos_chrome(self):
        result = get_default_browser_path("chrome")
        assert "Google Chrome" in result

    @mock.patch("sys.platform", "darwin")
    def test_macos_edge(self):
        result = get_default_browser_path("edge")
        assert "Microsoft Edge" in result

    @mock.patch("sys.platform", "darwin")
    def test_macos_firefox(self):
        result = get_default_browser_path("firefox")
        assert "firefox" in result.lower()

    @mock.patch("sys.platform", "darwin")
    def test_macos_brave(self):
        result = get_default_browser_path("brave")
        assert "Brave" in result

    @mock.patch("sys.platform", "darwin")
    def test_macos_opera(self):
        result = get_default_browser_path("opera")
        assert "Opera" in result

    @mock.patch("sys.platform", "darwin")
    def test_macos_operagx(self):
        result = get_default_browser_path("operagx")
        assert "Opera" in result

    @mock.patch("sys.platform", "linux")
    def test_linux_edge(self):
        result = get_default_browser_path("edge")
        assert result == "/usr/bin/microsoft-edge"

    @mock.patch("sys.platform", "linux")
    def test_linux_firefox(self):
        result = get_default_browser_path("firefox")
        assert result == "/usr/bin/firefox"

    @mock.patch("sys.platform", "linux")
    def test_linux_opera(self):
        result = get_default_browser_path("opera")
        assert result == "/usr/bin/opera"


class TestGetLinuxCursorPath:
    def test_returns_string(self):
        result = get_linux_cursor_path()
        assert isinstance(result, str)

    def test_returns_first_path_when_none_exist(self):
        with mock.patch("os.path.exists", return_value=False):
            result = get_linux_cursor_path()
            assert result == "/opt/Cursor/resources/app"

    def test_returns_existing_path(self):
        def mock_exists(path):
            return path == "/usr/share/cursor/resources/app"

        with mock.patch("os.path.exists", side_effect=mock_exists):
            result = get_linux_cursor_path()
            assert result == "/usr/share/cursor/resources/app"


class TestGetRandomWaitTime:
    def test_returns_float(self):
        config = {"Timing": {"page_load_wait": "0.5-1.5"}}
        result = get_random_wait_time(config, "page_load_wait")
        assert isinstance(result, float)

    def test_range_with_dash(self):
        config = {"Timing": {"page_load_wait": "0.5-1.5"}}
        result = get_random_wait_time(config, "page_load_wait")
        assert 0.5 <= result <= 1.5

    def test_range_with_comma(self):
        config = {"Timing": {"input_wait": "0.3,0.8"}}
        result = get_random_wait_time(config, "input_wait")
        assert 0.3 <= result <= 0.8

    def test_single_value(self):
        config = {"Timing": {"max_timeout": "5"}}
        result = get_random_wait_time(config, "max_timeout")
        assert result == 5.0

    def test_numeric_value(self):
        config = {"Timing": {"wait": 2.5}}
        result = get_random_wait_time(config, "wait")
        assert result == 2.5

    def test_missing_key_returns_default(self):
        config = {"Timing": {}}
        result = get_random_wait_time(config, "nonexistent_key")
        assert 0.5 <= result <= 1.5

    def test_missing_timing_section_returns_default(self):
        config = {}
        result = get_random_wait_time(config, "page_load_wait")
        assert 0.5 <= result <= 1.5

    def test_invalid_value_returns_default(self):
        config = {"Timing": {"wait": "invalid"}}
        result = get_random_wait_time(config, "wait")
        assert 0.5 <= result <= 1.5

    def test_none_config_returns_default(self):
        result = get_random_wait_time(None, "page_load_wait")
        assert 0.5 <= result <= 1.5
