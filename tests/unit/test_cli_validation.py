"""Additional CLI argument validation tests."""

import pytest

from cryptocore.cli_parser import (
    get_arguments,
    parse_aad,
    parse_nonce,
)


KEY = "00112233445566778899aabbccddeeff"
NONCE = "00112233445566778899aabb"


def test_parse_aad_none():
    assert parse_aad(None) == b""


def test_parse_aad_empty():
    assert parse_aad("") == b""


def test_parse_aad_valid():
    assert parse_aad("aabbcc") == b"\xaa\xbb\xcc"


@pytest.mark.parametrize("value", ["xyz", "123", "GG"])
def test_parse_aad_invalid(value):
    with pytest.raises(ValueError, match="AAD"):
        parse_aad(value)


def test_parse_nonce_valid():
    assert parse_nonce(NONCE) == bytes.fromhex(NONCE)


def test_parse_nonce_invalid_hex():
    with pytest.raises(ValueError, match="Nonce"):
        parse_nonce("invalid")


def test_parse_nonce_empty():
    with pytest.raises(ValueError, match="Nonce"):
        parse_nonce("")


def make_arguments(mode, operation, extra=None):
    arguments = [
        "--algorithm", "aes",
        "--mode", mode,
        operation,
        "--key", KEY,
        "--input", "input.bin",
    ]

    if extra:
        arguments.extend(extra)

    return arguments


@pytest.mark.parametrize("mode", [
    "ecb",
    "cbc",
    "cfb",
    "ofb",
    "ctr",
])
def test_aad_rejected_outside_gcm(mode):
    with pytest.raises(SystemExit) as error:
        get_arguments(
            make_arguments(
                mode,
                "--encrypt",
                ["--aad", "aabb"],
            )
        )

    assert error.value.code == 2


def test_nonce_rejected_outside_gcm():
    with pytest.raises(SystemExit) as error:
        get_arguments(
            make_arguments(
                "cbc",
                "--decrypt",
                ["--nonce", NONCE],
            )
        )

    assert error.value.code == 2


@pytest.mark.parametrize("parameter", [
    "--nonce",
    "--iv",
])
def test_manual_nonce_rejected_during_gcm_encryption(
    parameter,
):
    with pytest.raises(SystemExit) as error:
        get_arguments(
            make_arguments(
                "gcm",
                "--encrypt",
                [parameter, NONCE],
            )
        )

    assert error.value.code == 2


def test_gcm_rejects_iv_and_nonce_together():
    with pytest.raises(SystemExit) as error:
        get_arguments(
            make_arguments(
                "gcm",
                "--decrypt",
                [
                    "--iv", NONCE,
                    "--nonce", NONCE,
                ],
            )
        )

    assert error.value.code == 2


def test_gcm_accepts_explicit_nonce():
    args = get_arguments(
        make_arguments(
            "gcm",
            "--decrypt",
            ["--nonce", NONCE],
        )
    )

    assert args.nonce == NONCE


def test_gcm_accepts_iv_alias():
    args = get_arguments(
        make_arguments(
            "gcm",
            "--decrypt",
            ["--iv", NONCE],
        )
    )

    assert args.iv == NONCE


def test_gcm_accepts_aad():
    args = get_arguments(
        make_arguments(
            "gcm",
            "--encrypt",
            ["--aad", "aabbcc"],
        )
    )

    assert args.aad == "aabbcc"


def test_gcm_encryption_generates_nonce():
    args = get_arguments(
        make_arguments(
            "gcm",
            "--encrypt",
        )
    )

    assert args.nonce is None
    assert args.iv is None
    assert args.encrypt is True


def test_gcm_decryption_with_embedded_nonce():
    args = get_arguments(
        make_arguments(
            "gcm",
            "--decrypt",
        )
    )

    assert args.nonce is None
    assert args.iv is None
    assert args.decrypt is True