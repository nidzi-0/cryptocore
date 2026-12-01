"""Additional digest and HMAC validation tests."""

import hashlib
import hmac
import io
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from cryptocore.digest import (
    digest_main,
    hash_file,
    hmac_file,
    read_expected_hmac,
    verify_hmac,
    write_digest_result,
)


KEY = b"test-secret-key"
DATA = b"CryptoCore test message"


@pytest.mark.parametrize("algorithm, reference", [
    ("sha256", hashlib.sha256),
    ("sha3-256", hashlib.sha3_256),
])
def test_digest_stdin(
    monkeypatch, capsys, algorithm, reference
):
    monkeypatch.setattr(
        sys,
        "stdin",
        SimpleNamespace(buffer=io.BytesIO(DATA)),
    )

    result = digest_main([
        "--algorithm", algorithm,
        "--input", "-",
    ])

    assert result == 0
    assert reference(DATA).hexdigest() in capsys.readouterr().out


def test_hmac_stdin(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "stdin",
        SimpleNamespace(buffer=io.BytesIO(DATA)),
    )

    result = digest_main([
        "--algorithm", "sha256",
        "--input", "-",
        "--hmac",
        "--key", KEY.hex(),
    ])

    expected = hmac.new(
        KEY, DATA, hashlib.sha256
    ).hexdigest()

    assert result == 0
    assert expected in capsys.readouterr().out


def test_hmac_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        hmac_file(str(tmp_path / "missing.bin"), KEY)


def test_hmac_directory_rejected(tmp_path):
    with pytest.raises(IsADirectoryError):
        hmac_file(str(tmp_path), KEY)


@pytest.mark.parametrize("operation", [
    "hash",
    "hmac",
])
@pytest.mark.parametrize("error_type", [
    PermissionError,
    OSError,
])
def test_digest_file_read_errors(
    tmp_path, monkeypatch, operation, error_type
):
    source = tmp_path / "input.bin"
    source.write_bytes(DATA)

    def fake_open(*args, **kwargs):
        raise error_type("Simulated read error")

    monkeypatch.setattr(Path, "open", fake_open)

    with pytest.raises(error_type):
        if operation == "hash":
            hash_file(str(source), "sha256")
        else:
            hmac_file(str(source), KEY)


def test_write_digest_creates_directories(tmp_path):
    destination = tmp_path / "nested" / "result.txt"

    write_digest_result(
        str(destination),
        "test-digest",
    )

    assert destination.read_text(
        encoding="utf-8"
    ) == "test-digest\n"


@pytest.mark.parametrize("error_type", [
    PermissionError,
    IsADirectoryError,
    OSError,
])
def test_write_digest_errors(
    tmp_path, monkeypatch, error_type
):
    def fake_write(*args, **kwargs):
        raise error_type("Simulated write error")

    monkeypatch.setattr(
        Path,
        "write_text",
        fake_write,
    )

    with pytest.raises(error_type):
        write_digest_result(
            str(tmp_path / "result.txt"),
            "digest",
        )


def test_expected_hmac_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_expected_hmac(
            str(tmp_path / "missing.txt")
        )


def test_expected_hmac_directory(tmp_path):
    with pytest.raises(IsADirectoryError):
        read_expected_hmac(str(tmp_path))


@pytest.mark.parametrize("content", [
    "",
    "1234",
    "G" * 64,
])
def test_invalid_expected_hmac(tmp_path, content):
    path = tmp_path / "expected.txt"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError):
        read_expected_hmac(str(path))


@pytest.mark.parametrize("error_type", [
    PermissionError,
    OSError,
])
def test_expected_hmac_read_errors(
    tmp_path, monkeypatch, error_type
):
    path = tmp_path / "expected.txt"
    path.write_text("a" * 64, encoding="utf-8")

    def fake_read(*args, **kwargs):
        raise error_type("Simulated read error")

    monkeypatch.setattr(
        Path,
        "read_text",
        fake_read,
    )

    with pytest.raises(error_type):
        read_expected_hmac(str(path))


def test_verify_hmac_accepts_uppercase(tmp_path):
    expected = hmac.new(
        KEY, DATA, hashlib.sha256
    ).hexdigest()

    path = tmp_path / "expected.txt"

    path.write_text(
        expected.upper() + "  input.bin\n",
        encoding="utf-8",
    )

    assert verify_hmac(expected, str(path))


def test_digest_main_missing_file(tmp_path, capsys):
    result = digest_main([
        "--algorithm", "sha256",
        "--input", str(tmp_path / "missing.bin"),
    ])

    assert result == 1
    assert "Ошибка" in capsys.readouterr().err


@pytest.mark.parametrize("valid", [True, False])
def test_digest_main_hmac_verification(
    tmp_path, capsys, valid
):
    source = tmp_path / "input.bin"
    source.write_bytes(DATA)

    expected = hmac.new(
        KEY, DATA, hashlib.sha256
    ).hexdigest()

    if not valid:
        expected = "0" * 64

    verification_file = tmp_path / "expected.txt"
    verification_file.write_text(
        expected,
        encoding="utf-8",
    )

    result = digest_main([
        "--algorithm", "sha256",
        "--input", str(source),
        "--hmac",
        "--key", KEY.hex(),
        "--verify", str(verification_file),
    ])

    captured = capsys.readouterr()

    if valid:
        assert result == 0
        assert "[OK]" in captured.out
    else:
        assert result == 1
        assert "[ERROR]" in captured.err