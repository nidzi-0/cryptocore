import hashlib
import hmac

import pytest

from cryptocore.kdf.hkdf import (
    MAX_COUNTER,
    HMAC_OUTPUT_SIZE,
    derive_key,
)
from cryptocore.kdf.pbkdf2 import (
    MAX_BLOCK_INDEX,
    SHA256_DIGEST_SIZE,
    pbkdf2_hmac_sha256,
)
from cryptocore.mac.hmac import (
    HMACSHA256,
    xor_bytes,
)
from cryptocore.padding import (
    pad,
    unpad,
)


# =========================
# PBKDF2 edge cases
# =========================


def test_pbkdf2_rejects_invalid_password_type():
    with pytest.raises(
        TypeError,
        match="Password",
    ):
        pbkdf2_hmac_sha256(
            password=123,
            salt=b"salt",
            iterations=1,
            dklen=32,
        )


def test_pbkdf2_rejects_invalid_salt_type():
    with pytest.raises(
        TypeError,
        match="Salt",
    ):
        pbkdf2_hmac_sha256(
            password=b"password",
            salt="salt",
            iterations=1,
            dklen=32,
        )


def test_pbkdf2_rejects_invalid_iterations_type():
    with pytest.raises(
        TypeError,
        match="итераций",
    ):
        pbkdf2_hmac_sha256(
            password=b"password",
            salt=b"salt",
            iterations="100",
            dklen=32,
        )


def test_pbkdf2_rejects_invalid_length_type():
    with pytest.raises(
        TypeError,
        match="Длина ключа",
    ):
        pbkdf2_hmac_sha256(
            password=b"password",
            salt=b"salt",
            iterations=1,
            dklen="32",
        )


def test_pbkdf2_rejects_too_large_length():
    too_large = (
        MAX_BLOCK_INDEX
        * SHA256_DIGEST_SIZE
        + 1
    )

    with pytest.raises(
        ValueError,
        match="слишком велика",
    ):
        pbkdf2_hmac_sha256(
            password=b"password",
            salt=b"salt",
            iterations=1,
            dklen=too_large,
        )


# =========================
# Key hierarchy edge cases
# =========================


def test_derive_key_rejects_invalid_master_key():
    with pytest.raises(
        TypeError,
        match="Master key",
    ):
        derive_key(
            master_key="not-bytes",
            context="encryption",
            length=32,
        )


def test_derive_key_rejects_invalid_context_type():
    with pytest.raises(
        TypeError,
        match="Context",
    ):
        derive_key(
            master_key=b"K" * 32,
            context=123,
            length=32,
        )


def test_derive_key_rejects_invalid_length_type():
    with pytest.raises(
        TypeError,
        match="Длина ключа",
    ):
        derive_key(
            master_key=b"K" * 32,
            context="encryption",
            length="32",
        )


def test_derive_key_rejects_too_large_length():
    too_large = (
        MAX_COUNTER
        * HMAC_OUTPUT_SIZE
        + 1
    )

    with pytest.raises(
        ValueError,
        match="слишком велика",
    ):
        derive_key(
            master_key=b"K" * 32,
            context="encryption",
            length=too_large,
        )


# =========================
# HMAC edge cases
# =========================


def test_xor_bytes_rejects_different_lengths():
    with pytest.raises(
        ValueError,
        match="длины массивов",
    ):
        xor_bytes(
            b"\x01",
            b"\x01\x02",
        )


def test_hmac_digest_message_rejects_non_bytes():
    hmac_object = HMACSHA256(
        b"key"
    )

    with pytest.raises(
        TypeError,
        match="байтовые данные",
    ):
        hmac_object.digest_message(
            "message"
        )


def test_hmac_long_message_fallback():
    key = b"secret-key"

    # 56 байт специально:
    # это больше fast-path лимита 55.
    message = b"A" * 56

    result = HMACSHA256(
        key
    ).digest_message(
        message
    )

    expected = hmac.new(
        key,
        message,
        hashlib.sha256,
    ).digest()

    assert result == expected


def test_hmac_compute_returns_correct_hex():
    key = b"key"
    message = b"message"

    result = HMACSHA256(
        key
    ).compute(
        message
    )

    expected = hmac.new(
        key,
        message,
        hashlib.sha256,
    ).hexdigest()

    assert result == expected


# =========================
# PKCS#7 edge cases
# =========================


@pytest.mark.parametrize(
    "block_size",
    [
        0,
        256,
    ],
)
def test_pad_rejects_invalid_block_size(
    block_size,
):
    with pytest.raises(
        ValueError,
        match="от 1 до 255",
    ):
        pad(
            b"data",
            block_size=block_size,
        )


def test_unpad_rejects_non_block_aligned_data():
    with pytest.raises(
        ValueError,
        match="кратна размеру блока",
    ):
        unpad(
            b"12345",
            block_size=16,
        )


def test_unpad_rejects_invalid_padding_length():
    data = (
        b"A" * 15
        + b"\x00"
    )

    with pytest.raises(
        ValueError,
        match="Некорректный",
    ):
        unpad(
            data,
            block_size=16,
        )


def test_unpad_rejects_incorrect_padding_bytes():
    data = (
        b"A" * 12
        + b"\x04\x04\x03\x04"
    )

    with pytest.raises(
        ValueError,
        match="Некорректный",
    ):
        unpad(
            data,
            block_size=16,
        )