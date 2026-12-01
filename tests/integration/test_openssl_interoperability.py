"""Interoperability tests for CryptoCore."""

import shutil
import subprocess

import pytest

from Crypto.Cipher import AES

from cryptocore.modes.ecb import encrypt_ecb, decrypt_ecb
from cryptocore.modes.cbc import encrypt_cbc, decrypt_cbc
from cryptocore.modes.cfb import encrypt_cfb, decrypt_cfb
from cryptocore.modes.ofb import encrypt_ofb, decrypt_ofb
from cryptocore.modes.ctr import encrypt_ctr, decrypt_ctr
from cryptocore.modes.gcm import encrypt_gcm, decrypt_gcm

from cryptocore.hash.sha256 import SHA256
from cryptocore.hash.sha3_256 import SHA3_256
from cryptocore.mac.hmac import HMACSHA256


KEY = bytes.fromhex(
    "2b7e151628aed2a6abf7158809cf4f3c"
)

IV = bytes.fromhex(
    "000102030405060708090a0b0c0d0e0f"
)

NONCE = bytes.fromhex(
    "00112233445566778899aabb"
)

DATA = bytes(range(37))
AAD = b"CryptoCore associated data"

HMAC_KEY = b"interoperability-test-key"


@pytest.fixture(scope="module")
def openssl_command():
    candidates = []

    native_openssl = shutil.which("openssl")

    if native_openssl:
        candidates.append([native_openssl])

    wsl = shutil.which("wsl")

    if wsl:
        candidates.append([wsl, "openssl"])

    for command in candidates:
        try:
            result = subprocess.run(
                command + ["version"],
                capture_output=True,
                timeout=30,
            )

            if result.returncode == 0:
                return command

        except (OSError, subprocess.TimeoutExpired):
            continue

    pytest.skip("OpenSSL is unavailable")


def run_openssl(command, arguments, data):
    result = subprocess.run(
        command + arguments,
        input=data,
        capture_output=True,
        check=True,
        timeout=30,
    )

    return result.stdout


@pytest.mark.parametrize(
    "mode, encrypt, decrypt",
    [
        ("ecb", encrypt_ecb, decrypt_ecb),
        ("cbc", encrypt_cbc, decrypt_cbc),
        ("cfb", encrypt_cfb, decrypt_cfb),
        ("ofb", encrypt_ofb, decrypt_ofb),
        ("ctr", encrypt_ctr, decrypt_ctr),
    ],
)
def test_aes_matches_openssl(
    openssl_command,
    mode,
    encrypt,
    decrypt,
):
    arguments = [
        "enc",
        f"-aes-128-{mode}",
        "-K", KEY.hex(),
        "-nosalt",
    ]

    parameters = {
        "key": KEY,
    }

    if mode != "ecb":
        arguments.extend([
            "-iv", IV.hex(),
        ])

        parameters["iv"] = IV

    our_ciphertext = encrypt(
        DATA,
        **parameters,
    )

    openssl_ciphertext = run_openssl(
        openssl_command,
        arguments + ["-e"],
        DATA,
    )

    assert our_ciphertext == openssl_ciphertext

    assert decrypt(
        openssl_ciphertext,
        **parameters,
    ) == DATA

    assert run_openssl(
        openssl_command,
        arguments + ["-d"],
        our_ciphertext,
    ) == DATA


@pytest.mark.parametrize(
    "algorithm, hasher",
    [
        ("sha256", SHA256),
        ("sha3-256", SHA3_256),
    ],
)
def test_hash_matches_openssl(
    openssl_command,
    algorithm,
    hasher,
):
    our_hasher = hasher()
    our_hasher.update(DATA)

    expected = run_openssl(
        openssl_command,
        [
            "dgst",
            f"-{algorithm}",
            "-binary",
        ],
        DATA,
    )

    assert our_hasher.digest() == expected


def test_hmac_matches_openssl(openssl_command):
    mac = HMACSHA256(HMAC_KEY)
    mac.update(DATA)

    expected = run_openssl(
        openssl_command,
        [
            "dgst",
            "-sha256",
            "-mac", "HMAC",
            "-macopt",
            f"hexkey:{HMAC_KEY.hex()}",
            "-binary",
        ],
        DATA,
    )

    assert mac.digest() == expected


@pytest.mark.parametrize("aad", [b"", AAD])
def test_gcm_matches_pycryptodome(aad):
    our_ciphertext, our_tag = encrypt_gcm(
        data=DATA,
        key=KEY,
        nonce=NONCE,
        aad=aad,
    )

    reference = AES.new(
        KEY,
        AES.MODE_GCM,
        nonce=NONCE,
        mac_len=16,
    )

    reference.update(aad)

    expected_ciphertext, expected_tag = (
        reference.encrypt_and_digest(DATA)
    )

    assert our_ciphertext == expected_ciphertext
    assert our_tag == expected_tag

    assert decrypt_gcm(
        data=expected_ciphertext,
        tag=expected_tag,
        key=KEY,
        nonce=NONCE,
        aad=aad,
    ) == DATA


    reference_decryptor = AES.new(
        KEY,
        AES.MODE_GCM,
        nonce=NONCE,
        mac_len=16,
    )

    reference_decryptor.update(aad)

    assert reference_decryptor.decrypt_and_verify(
        our_ciphertext,
        our_tag,
    ) == DATA