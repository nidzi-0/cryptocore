"""Performance benchmarks for AES and hash algorithms."""

import hashlib
import time

import pytest

from cryptocore.csprng import generate_random_bytes

from cryptocore.modes.ecb import encrypt_ecb, decrypt_ecb
from cryptocore.modes.cbc import encrypt_cbc, decrypt_cbc
from cryptocore.modes.cfb import encrypt_cfb, decrypt_cfb
from cryptocore.modes.ofb import encrypt_ofb, decrypt_ofb
from cryptocore.modes.ctr import encrypt_ctr, decrypt_ctr
from cryptocore.modes.gcm import encrypt_gcm, decrypt_gcm

from cryptocore.hash.sha256 import SHA256
from cryptocore.hash.sha3_256 import SHA3_256


DATA_SIZE = 256 * 1024
DATA = bytes(range(256)) * 1024

KEY = generate_random_bytes(16)


def throughput(elapsed):
    return DATA_SIZE / (1024 * 1024) / elapsed


@pytest.mark.parametrize(
    "mode, encrypt, decrypt",
    [
        ("ECB", encrypt_ecb, decrypt_ecb),
        ("CBC", encrypt_cbc, decrypt_cbc),
        ("CFB", encrypt_cfb, decrypt_cfb),
        ("OFB", encrypt_ofb, decrypt_ofb),
        ("CTR", encrypt_ctr, decrypt_ctr),
    ],
)
def test_aes_performance(mode, encrypt, decrypt):
    parameters = {"key": KEY}

    if mode != "ECB":
        parameters["iv"] = generate_random_bytes(16)

    # Измерение времени шифрования.
    start = time.perf_counter()

    encrypted = encrypt(DATA, **parameters)

    encrypt_time = time.perf_counter() - start

    # Измерение времени расшифрования.
    start = time.perf_counter()

    decrypted = decrypt(encrypted, **parameters)

    decrypt_time = time.perf_counter() - start

    assert decrypted == DATA

    print(
        f"\nAES-128-{mode}"
        f"\nData size: {DATA_SIZE} bytes"
        f"\nEncryption: {encrypt_time:.6f} s"
        f"\nEncryption speed: "
        f"{throughput(encrypt_time):.3f} MiB/s"
        f"\nDecryption: {decrypt_time:.6f} s"
        f"\nDecryption speed: "
        f"{throughput(decrypt_time):.3f} MiB/s"
    )


def test_gcm_performance():
    nonce = generate_random_bytes(12)
    aad = b"CryptoCore benchmark"

    start = time.perf_counter()

    ciphertext, tag = encrypt_gcm(
        data=DATA,
        key=KEY,
        nonce=nonce,
        aad=aad,
    )

    encrypt_time = time.perf_counter() - start

    start = time.perf_counter()

    plaintext = decrypt_gcm(
        data=ciphertext,
        tag=tag,
        key=KEY,
        nonce=nonce,
        aad=aad,
    )

    decrypt_time = time.perf_counter() - start

    assert plaintext == DATA
    assert len(tag) == 16

    print(
        f"\nAES-128-GCM"
        f"\nData size: {DATA_SIZE} bytes"
        f"\nEncryption: {encrypt_time:.6f} s"
        f"\nEncryption speed: "
        f"{throughput(encrypt_time):.3f} MiB/s"
        f"\nDecryption: {decrypt_time:.6f} s"
        f"\nDecryption speed: "
        f"{throughput(decrypt_time):.3f} MiB/s"
    )


@pytest.mark.parametrize(
    "algorithm, hasher_class, reference",
    [
        ("SHA-256", SHA256, hashlib.sha256),
        ("SHA3-256", SHA3_256, hashlib.sha3_256),
    ],
)
def test_hash_performance(
    algorithm,
    hasher_class,
    reference,
):
    start = time.perf_counter()

    hasher = hasher_class()
    hasher.update(DATA)
    result = hasher.digest()

    elapsed = time.perf_counter() - start

    # Сравнение с эталонной реализацией.
    assert result == reference(DATA).digest()

    print(
        f"\n{algorithm}"
        f"\nData size: {DATA_SIZE} bytes"
        f"\nHashing time: {elapsed:.6f} s"
        f"\nHashing speed: "
        f"{throughput(elapsed):.3f} MiB/s"
    )