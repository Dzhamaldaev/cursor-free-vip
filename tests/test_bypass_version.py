import pytest

from bypass_version import compare_versions


class TestCompareVersions:
    def test_equal_versions(self):
        assert compare_versions("1.0.0", "1.0.0") == 0

    def test_first_greater_major(self):
        assert compare_versions("2.0.0", "1.0.0") == 1

    def test_second_greater_major(self):
        assert compare_versions("1.0.0", "2.0.0") == -1

    def test_first_greater_minor(self):
        assert compare_versions("1.2.0", "1.1.0") == 1

    def test_second_greater_minor(self):
        assert compare_versions("1.1.0", "1.2.0") == -1

    def test_first_greater_patch(self):
        assert compare_versions("1.0.2", "1.0.1") == 1

    def test_second_greater_patch(self):
        assert compare_versions("1.0.1", "1.0.2") == -1

    def test_different_length_versions(self):
        assert compare_versions("1.0", "1.0.0") == 0

    def test_different_length_first_greater(self):
        assert compare_versions("1.0.1", "1.0") == 1

    def test_different_length_second_greater(self):
        assert compare_versions("1.0", "1.0.1") == -1

    def test_single_segment_equal(self):
        assert compare_versions("5", "5") == 0

    def test_single_segment_different(self):
        assert compare_versions("3", "5") == -1

    def test_real_cursor_version_below_threshold(self):
        assert compare_versions("0.45.9", "0.46.0") == -1

    def test_real_cursor_version_at_threshold(self):
        assert compare_versions("0.46.0", "0.46.0") == 0

    def test_real_cursor_version_above_threshold(self):
        assert compare_versions("0.48.7", "0.46.0") == 1

    def test_zero_versions(self):
        assert compare_versions("0.0.0", "0.0.0") == 0

    def test_large_version_numbers(self):
        assert compare_versions("100.200.300", "100.200.299") == 1
