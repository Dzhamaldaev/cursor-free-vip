import re
from unittest import mock

import pytest

from logo import center_multiline_text


FIXED_WIDTH = 80


@pytest.fixture(autouse=True)
def _mock_terminal_width():
    """Pin terminal width so tests are deterministic regardless of env."""
    with mock.patch("logo.get_terminal_width", return_value=FIXED_WIDTH):
        yield


class TestCenterMultilineText:
    def test_returns_string(self):
        result = center_multiline_text("hello")
        assert isinstance(result, str)

    def test_single_line(self):
        result = center_multiline_text("hello")
        assert result.strip() == "hello"

    def test_preserves_line_count(self):
        text = "line1\nline2\nline3"
        result = center_multiline_text(text)
        assert len(result.split("\n")) == 3

    def test_empty_string(self):
        result = center_multiline_text("")
        assert isinstance(result, str)

    def test_strips_ansi_for_width_calculation(self):
        from colorama import Fore, Style

        colored = f"{Fore.RED}hello{Style.RESET_ALL}"
        plain = "hello"
        result_colored = center_multiline_text(colored)
        result_plain = center_multiline_text(plain)
        colored_padding = len(result_colored) - len(result_colored.lstrip())
        plain_padding = len(result_plain) - len(result_plain.lstrip())
        assert colored_padding == plain_padding

    def test_handle_chinese_false(self):
        result = center_multiline_text("test text", handle_chinese=False)
        assert "test text" in result

    def test_handle_chinese_true_ascii(self):
        result = center_multiline_text("test", handle_chinese=True)
        assert "test" in result

    def test_multiline_all_lines_padded(self):
        text = "short\na longer line\nx"
        result = center_multiline_text(text)
        lines = result.split("\n")
        for line in lines:
            if line.strip():
                assert line[0] == " " or line.strip() == line

    def test_padding_amount(self):
        result = center_multiline_text("hello")
        padding = len(result) - len(result.lstrip())
        expected = (FIXED_WIDTH - len("hello")) // 2
        assert padding == expected
