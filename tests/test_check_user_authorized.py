import hashlib
import struct

import pytest

from check_user_authorized import (
    generate_hashed64_hex,
    obfuscate_bytes,
    generate_cursor_checksum,
)


class TestGenerateHashed64Hex:
    def test_returns_hex_string(self):
        result = generate_hashed64_hex("test")
        assert isinstance(result, str)
        assert all(c in "0123456789abcdef" for c in result)

    def test_returns_64_char_hex(self):
        result = generate_hashed64_hex("hello")
        assert len(result) == 64

    def test_deterministic(self):
        a = generate_hashed64_hex("same_input")
        b = generate_hashed64_hex("same_input")
        assert a == b

    def test_different_inputs_differ(self):
        a = generate_hashed64_hex("input1")
        b = generate_hashed64_hex("input2")
        assert a != b

    def test_salt_changes_output(self):
        no_salt = generate_hashed64_hex("test")
        with_salt = generate_hashed64_hex("test", "salt")
        assert no_salt != with_salt

    def test_empty_string(self):
        result = generate_hashed64_hex("")
        expected = hashlib.sha256(b"").hexdigest()
        assert result == expected

    def test_known_value(self):
        result = generate_hashed64_hex("test", "machineId")
        expected = hashlib.sha256(b"testmachineId").hexdigest()
        assert result == expected

    def test_unicode_input(self):
        result = generate_hashed64_hex("unicode_test")
        assert len(result) == 64


class TestObfuscateBytes:
    def test_returns_bytearray(self):
        result = obfuscate_bytes(bytearray(b"\x00\x01\x02"))
        assert isinstance(result, bytearray)

    def test_same_length(self):
        data = bytearray(b"\x10\x20\x30\x40")
        result = obfuscate_bytes(data)
        assert len(result) == 4

    def test_empty_bytearray(self):
        result = obfuscate_bytes(bytearray())
        assert result == bytearray()

    def test_single_byte(self):
        data = bytearray(b"\x00")
        result = obfuscate_bytes(data)
        # byte_array[0] = ((0x00 ^ 165) + (0 % 256)) & 0xFF = 165
        assert result[0] == 165

    def test_two_bytes(self):
        data = bytearray(b"\x00\x00")
        result = obfuscate_bytes(data)
        # First: ((0x00 ^ 165) + 0) & 0xFF = 165
        assert result[0] == 165
        # Second: t=165, ((0x00 ^ 165) + 1) & 0xFF = 166
        assert result[1] == 166

    def test_modifies_in_place(self):
        data = bytearray(b"\x01\x02\x03")
        result = obfuscate_bytes(data)
        assert data is result

    def test_deterministic(self):
        data1 = bytearray(b"\x0A\x0B\x0C")
        data2 = bytearray(b"\x0A\x0B\x0C")
        assert obfuscate_bytes(data1) == obfuscate_bytes(data2)


class TestGenerateCursorChecksum:
    def test_returns_string(self):
        result = generate_cursor_checksum("test_token_value_here_1234567890")
        assert isinstance(result, str)

    def test_contains_slash_separator(self):
        result = generate_cursor_checksum("my_token_string_1234567890abcdef")
        assert "/" in result

    def test_contains_machine_ids(self):
        token = "sample_token_for_testing"
        result = generate_cursor_checksum(token)
        machine_id = generate_hashed64_hex(token, "machineId")
        mac_machine_id = generate_hashed64_hex(token, "macMachineId")
        assert machine_id in result
        assert mac_machine_id in result

    def test_non_empty_result(self):
        result = generate_cursor_checksum("a_token_value")
        assert len(result) > 0

    def test_strips_whitespace(self):
        result1 = generate_cursor_checksum("  token_value  ")
        result2 = generate_cursor_checksum("token_value")
        # Both should produce the same machine IDs
        machine_id1 = generate_hashed64_hex("token_value", "machineId")
        assert machine_id1 in result1
        assert machine_id1 in result2
