import pytest

import cryptocore.derive as derive_module

from cryptocore.derive import (
    create_derive_parser,
    derive_main,
    parse_salt,
)


def test_create_derive_parser_defaults():
    parser = create_derive_parser()

    args = parser.parse_args(
        [
            "--password",
            "secret",
        ]
    )

    assert args.password == "secret"
    assert args.salt is None
    assert args.iterations == 100_000
    assert args.length == 32
    assert args.algorithm == "pbkdf2"
    assert args.output_file is None


def test_create_derive_parser_explicit_values():
    parser = create_derive_parser()

    args = parser.parse_args(
        [
            "--password",
            "secret",
            "--salt",
            "73616c74",
            "--iterations",
            "5000",
            "--length",
            "16",
            "--algorithm",
            "pbkdf2",
            "--output",
            "key.bin",
        ]
    )

    assert args.password == "secret"
    assert args.salt == "73616c74"
    assert args.iterations == 5000
    assert args.length == 16
    assert args.algorithm == "pbkdf2"
    assert args.output_file == "key.bin"


def test_parse_salt_fixed():
    result = parse_salt(
        "73616c74"
    )

    assert result == b"salt"


def test_parse_salt_generated(
    monkeypatch,
):
    expected = b"A" * 16

    monkeypatch.setattr(
        derive_module,
        "generate_random_bytes",
        lambda size: expected,
    )

    result = parse_salt(
        None
    )

    assert result == expected


def test_parse_salt_invalid_hex():
    with pytest.raises(
        ValueError,
        match="шестнадцатеричной",
    ):
        parse_salt(
            "not-hex"
        )


def test_parse_salt_empty():
    with pytest.raises(
        ValueError,
        match="не может быть пустым",
    ):
        parse_salt(
            ""
        )


def test_derive_main_success(
    monkeypatch,
    capsys,
):
    received = {}

    def fake_pbkdf2(
        password,
        salt,
        iterations,
        dklen,
    ):
        received["password"] = password
        received["salt"] = salt
        received["iterations"] = iterations
        received["dklen"] = dklen

        return b"\x01\x02\x03\x04"

    monkeypatch.setattr(
        derive_module,
        "pbkdf2_hmac_sha256",
        fake_pbkdf2,
    )

    result = derive_main(
        [
            "--password",
            "secret",
            "--salt",
            "73616c74",
            "--iterations",
            "5",
            "--length",
            "4",
        ]
    )

    captured = capsys.readouterr()

    assert result == 0

    assert (
        captured.out.strip()
        == "01020304 73616c74"
    )

    assert received == {
        "password": "secret",
        "salt": b"salt",
        "iterations": 5,
        "dklen": 4,
    }


def test_derive_main_writes_output(
    monkeypatch,
):
    written = {}

    monkeypatch.setattr(
        derive_module,
        "pbkdf2_hmac_sha256",
        lambda **kwargs: b"\xaa" * 8,
    )

    def fake_write_file(
        file_path,
        data,
    ):
        written["file_path"] = (
            file_path
        )
        written["data"] = data

    monkeypatch.setattr(
        derive_module,
        "write_file",
        fake_write_file,
    )

    result = derive_main(
        [
            "--password",
            "secret",
            "--salt",
            "73616c74",
            "--iterations",
            "1",
            "--length",
            "8",
            "--output",
            "derived.bin",
        ]
    )

    assert result == 0

    assert written == {
        "file_path": "derived.bin",
        "data": b"\xaa" * 8,
    }


def test_derive_main_rejects_zero_iterations(
    capsys,
):
    result = derive_main(
        [
            "--password",
            "secret",
            "--iterations",
            "0",
        ]
    )

    captured = capsys.readouterr()

    assert result == 1

    assert (
        "Количество итераций"
        in captured.err
    )


def test_derive_main_rejects_zero_length(
    capsys,
):
    result = derive_main(
        [
            "--password",
            "secret",
            "--length",
            "0",
        ]
    )

    captured = capsys.readouterr()

    assert result == 1

    assert (
        "Длина ключа"
        in captured.err
    )


def test_derive_main_handles_runtime_error(
    monkeypatch,
    capsys,
):
    def raise_error(
        **kwargs,
    ):
        raise RuntimeError(
            "test failure"
        )

    monkeypatch.setattr(
        derive_module,
        "pbkdf2_hmac_sha256",
        raise_error,
    )

    result = derive_main(
        [
            "--password",
            "secret",
            "--salt",
            "73616c74",
            "--iterations",
            "1",
        ]
    )

    captured = capsys.readouterr()

    assert result == 1
    assert "test failure" in captured.err