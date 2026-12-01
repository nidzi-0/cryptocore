"""Direct unit tests for public APIs identified by the Sprint 8 inventory."""

import hashlib
import hmac
from argparse import ArgumentParser

import pytest
from Crypto.Cipher import AES

from cryptocore.aead.encrypt_then_mac import (
    EncryptThenMACAuthenticationError, derive_keys, compute_tag,
    encrypt_then_mac, decrypt_then_verify,
)
from cryptocore.cli_parser import create_parser
from cryptocore.digest import create_hasher, parse_hmac_key
from cryptocore.digest_cli import create_digest_parser, get_digest_arguments
from cryptocore.hash.sha256 import (
    SHA256, right_rotate, choose, majority, big_sigma_0, big_sigma_1,
    small_sigma_0,
)
from cryptocore.hash.sha3_256 import rotate_left
from cryptocore.modes.cbc import validate_iv
from cryptocore.modes.ctr import process_ctr
from cryptocore.modes.ecb import validate_key
from cryptocore.modes.gcm import (
    AuthenticationError, ghash, increment_counter32, encrypt_gcm, decrypt_gcm,
)
from cryptocore.modes.ofb import process_ofb

KEY = bytes(range(16))
IV = bytes(range(16, 32))
DATA = b"Public API test message with a partial block"
AAD = b"Fixed metadata"
MASTER = b"unit-test-master-key"


def test_derive_keys_against_reference():
    enc, mac = derive_keys(MASTER)
    assert enc == hmac.digest(MASTER, b"CryptoCore-ETM-encryption-key", "sha256")[:16]
    assert mac == hmac.digest(MASTER, b"CryptoCore-ETM-mac-key", "sha256")


def test_compute_tag_against_reference():
    assert compute_tag(KEY, DATA, AAD) == hmac.digest(KEY, DATA + AAD, "sha256")


def test_encrypt_then_mac_format():
    packet = encrypt_then_mac(DATA, MASTER, AAD)
    assert len(packet) == 16 + len(DATA) + 32
    enc, mac = derive_keys(MASTER)
    reference = AES.new(enc, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(packet[:16], "big"))
    assert reference.decrypt(packet[16:-32]) == DATA
    assert packet[-32:] == hmac.digest(mac, packet[:-32] + AAD, "sha256")


def test_decrypt_then_verify_roundtrip():
    assert decrypt_then_verify(encrypt_then_mac(DATA, MASTER, AAD), MASTER, AAD) == DATA


def test_encrypt_then_mac_authentication_error():
    packet = encrypt_then_mac(DATA, MASTER, AAD)
    damaged = packet[:-1] + bytes([packet[-1] ^ 1])
    with pytest.raises(EncryptThenMACAuthenticationError):
        decrypt_then_verify(damaged, MASTER, AAD)


def test_create_parser():
    parser = create_parser()
    assert isinstance(parser, ArgumentParser)
    args = parser.parse_args(["--algorithm", "aes", "--mode", "gcm", "--encrypt", "--input", "x"])
    assert args.encrypt and args.mode == "gcm" and args.input_file == "x"


@pytest.mark.parametrize("algorithm, reference", [("sha256", hashlib.sha256), ("sha3-256", hashlib.sha3_256)])
def test_create_hasher(algorithm, reference):
    hasher = create_hasher(algorithm)
    hasher.update(DATA)
    assert hasher.digest() == reference(DATA).digest()


def test_create_hasher_unknown():
    with pytest.raises(ValueError):
        create_hasher("unknown")


@pytest.mark.parametrize("value, expected", [("00aBff", b"\x00\xab\xff"), ("", b"")])
def test_parse_hmac_key(value, expected):
    assert parse_hmac_key(value) == expected


@pytest.mark.parametrize("value", ["a", "gg", "00 1"])
def test_parse_hmac_key_invalid(value):
    with pytest.raises(ValueError):
        parse_hmac_key(value)


def test_create_digest_parser():
    parser = create_digest_parser()
    assert isinstance(parser, ArgumentParser)
    args = parser.parse_args(["--algorithm", "sha256", "--input", "-"])
    assert args.input_file == "-" and not args.hmac


def test_get_digest_arguments():
    args = get_digest_arguments(["--algorithm", "sha256", "--input", "-", "--hmac", "--key", "00", "--verify", "tag.txt"])
    assert args.hmac and args.key == "00" and args.verify_file == "tag.txt"


@pytest.mark.parametrize("extra", [["--key", "00"], ["--verify", "tag.txt"], ["--hmac"]])
def test_get_digest_arguments_invalid(extra):
    with pytest.raises(SystemExit) as exc:
        get_digest_arguments(["--algorithm", "sha256", "--input", "-"] + extra)
    assert exc.value.code == 2


def test_right_rotate():
    assert right_rotate(0x80000001, 1) == 0xC0000000
    assert right_rotate(0x12345678, 0) == 0x12345678


def test_choose():
    assert choose(0b1010, 0b1100, 0b0011) == 0b1001


def test_majority():
    assert majority(0b1010, 0b1100, 0b0011) == 0b1010


@pytest.mark.parametrize("operation, shifts, logical", [(big_sigma_0, (2, 13, 22), None), (big_sigma_1, (6, 11, 25), None), (small_sigma_0, (7, 18), 3)])
def test_sha256_sigma_functions(operation, shifts, logical):
    # Независимое вычисление вращений через строку из 32 бит.
    value = 0x12345678
    bits = f"{value:032b}"
    expected = 0
    for shift in shifts:
        expected ^= int(bits[-shift:] + bits[:-shift], 2)
    if logical is not None:
        expected ^= value >> logical
    assert operation(value) == expected


def test_sha256_copy():
    original = SHA256()
    original.update(b"prefix")
    copied = original.copy()
    original.update(b"A")
    copied.update(b"B")
    assert original.digest() == hashlib.sha256(b"prefixA").digest()
    assert copied.digest() == hashlib.sha256(b"prefixB").digest()


def test_rotate_left():
    assert rotate_left(0x8000000000000001, 1) == 3
    assert rotate_left(0x1234, 0) == 0x1234


@pytest.mark.parametrize("validator", [validate_key, validate_iv])
def test_validators_accept_16_bytes(validator):
    assert validator(KEY) is None


@pytest.mark.parametrize("validator", [validate_key, validate_iv])
@pytest.mark.parametrize("size", [0, 15, 17])
def test_validators_reject_wrong_length(validator, size):
    with pytest.raises(ValueError):
        validator(bytes(size))


def test_process_ctr_against_reference():
    reference = AES.new(KEY, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(IV, "big"))
    ciphertext = process_ctr(DATA, KEY, IV)
    assert ciphertext == reference.encrypt(DATA)
    assert process_ctr(ciphertext, KEY, IV) == DATA


def test_process_ofb_against_reference():
    ciphertext = process_ofb(DATA, KEY, IV)
    assert ciphertext == AES.new(KEY, AES.MODE_OFB, iv=IV).encrypt(DATA)
    assert process_ofb(ciphertext, KEY, IV) == DATA


def test_ghash_known_answer():
    subkey = bytes.fromhex("66e94bd4ef8a2c3b884cfa59ca342b2e")
    ciphertext = bytes.fromhex("0388dace60b6a392f328c2b971b2fe78")
    assert ghash(subkey, b"", ciphertext).hex() == "f38cbb1ad69223dcc3457ae5b6b0f885"


def test_increment_counter32():
    prefix = b"\x12" * 12
    assert increment_counter32(prefix + b"\x00\x00\x00\x01") == prefix + b"\x00\x00\x00\x02"
    assert increment_counter32(prefix + b"\xff" * 4) == prefix + b"\x00" * 4


def test_encrypt_gcm_known_answer():
    ciphertext, tag = encrypt_gcm(bytes(16), bytes(16), bytes(12))
    assert ciphertext.hex() == "0388dace60b6a392f328c2b971b2fe78"
    assert tag.hex() == "ab6e47d42cec13bdf53a67b21257bddf"


def test_decrypt_gcm_known_answer():
    ciphertext = bytes.fromhex("0388dace60b6a392f328c2b971b2fe78")
    tag = bytes.fromhex("ab6e47d42cec13bdf53a67b21257bddf")
    assert decrypt_gcm(ciphertext, tag, bytes(16), bytes(12)) == bytes(16)
    with pytest.raises(AuthenticationError):
        decrypt_gcm(ciphertext, tag, bytes(16), bytes(12), b"wrong AAD")
def test_sha256_small_sigma_1():
    from cryptocore.hash.sha256 import small_sigma_1

    assert small_sigma_1(0x00000000) == 0x00000000
    assert small_sigma_1(0x00000001) == 0x0000A000
    assert small_sigma_1(0xFFFFFFFF) == 0x003FFFFF
