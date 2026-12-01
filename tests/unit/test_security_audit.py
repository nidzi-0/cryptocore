"""Regression tests for the Sprint 8 security audit."""

import pytest

import cryptocore.modes.gcm as gcm

from cryptocore.padding import pad, unpad


@pytest.mark.parametrize(
    "block_size",
    [-1, 0, 256, 1000],
)
def test_pad_invalid_block_size(block_size):
    with pytest.raises(ValueError):
        pad(b"test", block_size)


@pytest.mark.parametrize(
    "block_size",
    [-1, 0, 256, 1000],
)
def test_unpad_invalid_block_size(block_size):
    with pytest.raises(ValueError):
        unpad(b"test", block_size)


class DummyCipher:
    """Test cipher for checking GCM size limits."""

    def encrypt(self, block):
        return b"\x00" * 16


def test_gcm_counter_limit_accepted(monkeypatch):
    # Уменьшаем предел для проверки без выделения
    # нескольких десятков гигабайт памяти.
    monkeypatch.setattr(
        gcm,
        "COUNTER_MODULUS",
        4,
    )

    data = b"A" * 32

    result = gcm._gctr(
        DummyCipher(),
        b"\x00" * 16,
        data,
    )

    assert result == data


@pytest.mark.parametrize(
    "size",
    [33, 48, 64],
)
def test_gcm_counter_limit_exceeded(
    monkeypatch,
    size,
):
    monkeypatch.setattr(
        gcm,
        "COUNTER_MODULUS",
        4,
    )

    with pytest.raises(ValueError):
        gcm._gctr(
            DummyCipher(),
            b"\x00" * 16,
            b"A" * size,
        )
@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize("nonce_size", [12, 16])
def test_ghash_cache_cleanup(streaming, nonce_size):
    from io import BytesIO

    from cryptocore.modes.gcm import (
        GCM,
        AuthenticationError,
        _build_gf_multiplication_table,
    )

    from cryptocore.aead.gcm_stream import (
        GCMStreamingAAD,
    )

    cache = _build_gf_multiplication_table
    cache.cache_clear()

    key = bytes(range(16))
    nonce = bytes(range(nonce_size))
    data = b"Security audit test"
    aad = b"Associated data"

    cipher_class = GCMStreamingAAD if streaming else GCM
    cipher = cipher_class(key, nonce)

    assert cache.cache_info().currsize == 0

    def get_aad():
        return BytesIO(aad) if streaming else aad

    ciphertext, tag = cipher.encrypt(data, get_aad())

    assert cache.cache_info().currsize == 0

    assert cipher.decrypt(
        ciphertext,
        tag,
        get_aad(),
    ) == data

    assert cache.cache_info().currsize == 0

    wrong_tag = bytes([tag[0] ^ 1]) + tag[1:]

    with pytest.raises(AuthenticationError):
        cipher.decrypt(
            ciphertext,
            wrong_tag,
            get_aad(),
        )

    assert cache.cache_info().currsize == 0


def test_ghash_cache_cleanup_on_stream_error():
    from cryptocore.modes.gcm import (
        _build_gf_multiplication_table,
    )

    from cryptocore.aead.gcm_stream import (
        ghash_aad_stream,
    )

    class BrokenStream:
        def read(self, size):
            raise OSError("Simulated stream error")

    with pytest.raises(OSError):
        ghash_aad_stream(
            b"\x01" * 16,
            BrokenStream(),
            b"ciphertext",
        )

    assert (
        _build_gf_multiplication_table
        .cache_info()
        .currsize == 0
    )
@pytest.mark.parametrize(
    "scenario",
    ["success", "kdf_error", "invalid_iterations"],
)
def test_password_reference_cleanup(
    monkeypatch,
    scenario,
):
    from argparse import Namespace
    from types import SimpleNamespace

    import cryptocore.derive as derive_module

    args = Namespace(
        password="test-password",
        salt="73616c74",
        iterations=(
            0 if scenario == "invalid_iterations"
            else 1
        ),
        length=32,
        output_file=None,
        algorithm="pbkdf2",
    )

    parser = SimpleNamespace(
        parse_args=lambda argv: args
    )

    monkeypatch.setattr(
        derive_module,
        "create_derive_parser",
        lambda: parser,
    )

    def fake_pbkdf2(**kwargs):
        if scenario == "kdf_error":
            raise ValueError("Simulated KDF error")

        return b"\x01" * 32

    monkeypatch.setattr(
        derive_module,
        "pbkdf2_hmac_sha256",
        fake_pbkdf2,
    )

    result = derive_module.derive_main([])

    assert result == (
        0 if scenario == "success" else 1
    )

    assert args.password is None