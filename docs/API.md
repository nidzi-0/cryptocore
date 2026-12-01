# CryptoCore API Documentation

## Version

CryptoCore version:

```text
1.2.0
```

Compatibility:

- Python 3.10+
- PyCryptodome 3.20+
- Windows, Linux and WSL
- pytest for automated testing
- OpenSSL is optional and is used for interoperability tests

CryptoCore is an educational cryptographic library and CLI.

The project includes:

- AES-128 ECB
- AES-128 CBC
- AES-128 CFB-128
- AES-128 OFB
- AES-128 CTR
- AES-128 GCM
- SHA-256
- SHA3-256
- HMAC-SHA256
- PBKDF2-HMAC-SHA256
- key hierarchy
- CSPRNG
- Encrypt-then-MAC
- streaming AAD support

---

# Module Relationship Diagram

```text
                         cryptocore.main
                              |
          +-------------------+-------------------+
          |                   |                   |
     cli_parser            digest              derive
          |                   |                   |
          |              hash / mac              kdf
          |                   |                   |
          +----------+--------+----------+--------+
                     |
                   modes
                     |
       +-------------+--------------+
       |             |              |
      AES           GCM            AEAD
       |             |              |
       +-------------+--------------+
                     |
                   CSPRNG
```

Important relationships:

```text
PBKDF2
  |
  +-- HMAC-SHA256
        |
        +-- SHA-256

AES-GCM
  |
  +-- AES block primitive
  +-- GHASH
        |
        +-- GF(2^128)

Encrypt-then-MAC
  |
  +-- AES-CTR
  +-- HMAC-SHA256
```

---

# AES Block Cipher

CryptoCore uses the AES primitive from:

```python
Crypto.Cipher.AES
```

provided by PyCryptodome.

CryptoCore does not expose a separate `cryptocore.aes` public module.

AES mode logic is implemented in:

```text
cryptocore.modes
```

The AES key size used by CryptoCore is:

```text
16 bytes
```

which corresponds to AES-128.

---

# Module: cryptocore.modes.ecb

Implements AES-128 ECB mode.

ECB should generally be used only for testing and interoperability because equal plaintext blocks produce equal ciphertext blocks.

## `validate_key(key: bytes) -> None`

Validates an AES-128 key.

### Parameters

- `key` (`bytes`) — AES key.

Required length:

```text
16 bytes
```

### Returns

`None`.

### Raises

- `ValueError` if the key length is invalid.

---

## `encrypt_ecb(data: bytes, key: bytes) -> bytes`

Encrypts data using AES-128 ECB.

PKCS#7 padding is added automatically.

### Parameters

- `data` (`bytes`) — plaintext.
- `key` (`bytes`) — 16-byte AES key.

### Returns

`bytes` containing ciphertext.

### Example

```python
from cryptocore.modes.ecb import encrypt_ecb

key = bytes.fromhex(
    "000102030405060708090a0b0c0d0e0f"
)

ciphertext = encrypt_ecb(
    b"CryptoCore",
    key,
)
```

### Security considerations

ECB does not hide repeated plaintext patterns.

For normal authenticated encryption, AES-GCM should be preferred.

---

## `decrypt_ecb(data: bytes, key: bytes) -> bytes`

Decrypts AES-128 ECB ciphertext.

PKCS#7 padding is verified and removed.

### Parameters

- `data` (`bytes`) — ciphertext.
- `key` (`bytes`) — AES-128 key.

### Returns

Decrypted plaintext as `bytes`.

### Raises

- `ValueError` for invalid key length.
- `ValueError` for malformed PKCS#7 padding.

---

# Module: cryptocore.modes.cbc

Implements AES-128 CBC mode.

## `xor_bytes(first: bytes, second: bytes) -> bytes`

Performs byte-by-byte XOR.

### Parameters

- `first` — first byte sequence.
- `second` — second byte sequence.

### Returns

XOR result as `bytes`.

---

## `validate_iv(iv: bytes) -> None`

Validates the CBC initialization vector.

Required IV size:

```text
16 bytes
```

### Raises

`ValueError` for an invalid IV length.

---

## `encrypt_cbc(data: bytes, key: bytes, iv: bytes) -> bytes`

Encrypts plaintext using AES-128 CBC.

### Parameters

- `data` — plaintext.
- `key` — 16-byte AES key.
- `iv` — 16-byte initialization vector.

### Returns

CBC ciphertext.

PKCS#7 padding is automatically applied.

### Security considerations

A fresh unpredictable IV should be used for every encryption.

CBC does not provide authentication by itself.

---

## `decrypt_cbc(data: bytes, key: bytes, iv: bytes) -> bytes`

Decrypts AES-CBC ciphertext.

### Returns

Plaintext with PKCS#7 padding removed.

### Raises

- `ValueError` for invalid key.
- `ValueError` for invalid IV.
- `ValueError` for invalid padding.

---

# Module: cryptocore.modes.cfb

Implements AES-128 CFB-128.

## `encrypt_cfb(data: bytes, key: bytes, iv: bytes) -> bytes`

Encrypts arbitrary-length plaintext using CFB-128.

No padding is used.

## `decrypt_cfb(data: bytes, key: bytes, iv: bytes) -> bytes`

Decrypts CFB-128 ciphertext.

### Security considerations

The IV must not be reused with the same key.

CFB provides confidentiality but not authentication.

---

# Module: cryptocore.modes.ofb

Implements AES-128 OFB.

## `process_ofb(data: bytes, key: bytes, iv: bytes) -> bytes`

Core OFB operation.

The same function can process encryption and decryption because OFB generates a keystream independently of the input data.

## `encrypt_ofb(data: bytes, key: bytes, iv: bytes) -> bytes`

Encrypts data using OFB.

## `decrypt_ofb(data: bytes, key: bytes, iv: bytes) -> bytes`

Decrypts OFB ciphertext.

### Security considerations

Never reuse the same key/IV pair.

Reusing an OFB keystream can expose relationships between plaintexts.

---

# Module: cryptocore.modes.ctr

Implements AES-128 CTR.

## `increment_counter(counter: bytes) -> bytes`

Increments a 128-bit counter.

### Parameters

- `counter` — current counter value.

### Returns

Next counter value.

---

## `process_ctr(data: bytes, key: bytes, iv: bytes) -> bytes`

Core CTR processing function.

The operation is identical for encryption and decryption.

---

## `encrypt_ctr(data: bytes, key: bytes, iv: bytes) -> bytes`

Encrypts data using AES-CTR.

---

## `decrypt_ctr(data: bytes, key: bytes, iv: bytes) -> bytes`

Decrypts AES-CTR ciphertext.

### Security considerations

The same counter/IV must never be reused with the same key.

CTR provides confidentiality but no authentication.

Use GCM or Encrypt-then-MAC when integrity protection is required.

---

# Module: cryptocore.modes.gcm

Implements AES-128 GCM and GHASH.

The implementation uses the AES block primitive but implements GCM logic independently.

---

## `AuthenticationError`

```python
class AuthenticationError(ValueError)
```

Raised when AES-GCM authentication fails.

Typical causes:

- incorrect key;
- incorrect AAD;
- modified ciphertext;
- modified authentication tag.

Plaintext must not be released after this exception.

---

## `xor_bytes(first: bytes, second: bytes) -> bytes`

Performs XOR of two byte strings.

---

## `gf_multiply(x: int, y: int) -> int`

Reference multiplication in:

```text
GF(2^128)
```

using the GCM reduction polynomial.

This implementation is primarily used as a correctness reference.

---

## `gf_multiply_precomputed(x: int, y: int) -> int`

Optimized GF(2^128) multiplication.

Uses a precomputed lookup table.

### Returns

128-bit integer product in GF(2^128).

---

## `ghash(hash_subkey: bytes, aad: bytes = b"", ciphertext: bytes = b"") -> bytes`

Computes GHASH authentication data.

### Parameters

- `hash_subkey` — 16-byte GCM hash subkey.
- `aad` — additional authenticated data.
- `ciphertext` — encrypted data.

### Returns

16-byte GHASH value.

---

## `increment_counter32(counter: bytes) -> bytes`

Increments the final 32 bits of a GCM counter block.

---

## `GCM`

```python
GCM(key: bytes, nonce: bytes)
```

AES-GCM object.

### Parameters

- `key` — 16-byte AES-128 key.
- `nonce` — GCM nonce.

Recommended nonce length:

```text
12 bytes
```

### `encrypt(plaintext: bytes, aad: bytes = b"") -> tuple[bytes, bytes]`

Encrypts and authenticates plaintext.

Returns:

```text
(ciphertext, authentication_tag)
```

Authentication tag length:

```text
16 bytes
```

### `decrypt(ciphertext: bytes, tag: bytes, aad: bytes = b"") -> bytes`

Authenticates and decrypts ciphertext.

### Raises

`AuthenticationError` when tag verification fails.

### Security considerations

Never reuse a nonce with the same GCM key.

Authentication must succeed before plaintext is accepted.

---

## `encrypt_gcm(data: bytes, key: bytes, nonce: bytes, aad: bytes = b"") -> tuple[bytes, bytes]`

Convenience function for GCM encryption.

### Returns

```text
ciphertext, tag
```

---

## `decrypt_gcm(data: bytes, tag: bytes, key: bytes, nonce: bytes, aad: bytes = b"") -> bytes`

Convenience function for authenticated GCM decryption.

### Raises

`AuthenticationError` if authentication fails.

---

# Module: cryptocore.hash.sha256

Custom SHA-256 implementation.

The primary implementation does not use `hashlib`.

## `SHA256`

Streaming SHA-256 class.

### Example

```python
from cryptocore.hash.sha256 import SHA256

hasher = SHA256()

hasher.update(
    b"Crypto"
)

hasher.update(
    b"Core"
)

print(
    hasher.hexdigest()
)
```

---

### `update(data) -> SHA256`

Adds data to the hash state.

Accepted types:

- `bytes`
- `bytearray`
- `memoryview`

Returns the SHA256 object.

---

### `digest() -> bytes`

Returns the 32-byte SHA-256 digest.

---

### `hexdigest() -> str`

Returns the SHA-256 digest as a hexadecimal string.

---

### `copy() -> SHA256`

Returns an independent copy of the current SHA-256 state.

Used by optimized HMAC processing.

---

### `SHA256.hash(data) -> str`

Convenience class method.

Returns the hexadecimal SHA-256 digest.

---

## SHA-256 helper functions

The module also provides:

```text
right_rotate()
choose()
majority()
big_sigma_0()
big_sigma_1()
small_sigma_0()
small_sigma_1()
process_block()
```

These implement the internal SHA-256 compression operations.

They are exposed primarily for testing and internal cryptographic components.

---

# Module: cryptocore.hash.sha3_256

Custom SHA3-256 implementation using Keccak-f[1600].

## `SHA3_256`

Streaming SHA3-256 class.

### `update(data) -> SHA3_256`

Adds data to the current hash state.

### `digest() -> bytes`

Returns a 32-byte SHA3-256 digest.

### `hexdigest() -> str`

Returns hexadecimal digest representation.

### `SHA3_256.hash(data) -> str`

Convenience class method.

---

## SHA3 helper functions

```text
rotate_left()
keccak_f1600()
absorb_block()
```

These functions implement internal Keccak operations.

---

# Module: cryptocore.mac.hmac

Implements HMAC-SHA256 using the custom SHA-256 implementation.

## `xor_bytes(first: bytes, second: bytes) -> bytes`

Performs XOR between two equal-length byte strings.

### Raises

`ValueError` if lengths differ.

---

## `HMACSHA256`

```python
HMACSHA256(key: bytes)
```

Creates an HMAC-SHA256 object.

### Parameters

- `key` — HMAC key.

Keys longer than the SHA-256 block size are first hashed.

Shorter keys are zero-padded according to HMAC rules.

---

### `update(data) -> HMACSHA256`

Adds data to the current HMAC calculation.

Accepted types:

- `bytes`
- `bytearray`
- `memoryview`

---

### `digest() -> bytes`

Returns the 32-byte authentication code.

---

### `hexdigest() -> str`

Returns HMAC as hexadecimal text.

---

### `digest_message(message) -> bytes`

Computes HMAC for a complete message.

Includes an optimized processing path for short messages used by PBKDF2.

---

### `compute(message) -> str`

Returns HMAC as hexadecimal string.

### Security considerations

HMAC keys should be generated using a cryptographically secure random source.

When verifying MAC values, constant-time comparison should be used.

---

# Module: cryptocore.kdf.pbkdf2

Implements PBKDF2-HMAC-SHA256.

## `pbkdf2_hmac_sha256(password, salt, iterations=100000, dklen=32) -> bytes`

Complete signature:

```python
pbkdf2_hmac_sha256(
    password: bytes | str,
    salt: bytes,
    iterations: int = 100_000,
    dklen: int = 32,
) -> bytes
```

### Parameters

- `password` — password as UTF-8 string or bytes.
- `salt` — salt as bytes.
- `iterations` — PBKDF2 iteration count.
- `dklen` — required key length in bytes.

### Returns

Derived key of exactly `dklen` bytes.

### Raises

- `TypeError` for invalid parameter types.
- `ValueError` if iteration count is not positive.
- `ValueError` if key length is not positive.
- `ValueError` if requested output is too large.

### Example

```python
from cryptocore.kdf.pbkdf2 import (
    pbkdf2_hmac_sha256,
)

key = pbkdf2_hmac_sha256(
    password="MyPassword",
    salt=b"unique-salt",
    iterations=100_000,
    dklen=32,
)

print(
    key.hex()
)
```

### Security considerations

Use:

- a unique random salt;
- a sufficiently large iteration count;
- strong passwords.

Salt does not need to be secret.

---

# Module: cryptocore.kdf.hkdf

The file name is `hkdf.py`, but Sprint 7 implements the simplified HMAC-based key hierarchy required by the project rather than full RFC HKDF.

## `derive_key(master_key: bytes, context: str, length: int = 32) -> bytes`

Derives application-specific keys from a master key.

Uses:

```text
HMAC(master_key, context || counter)
```

### Parameters

- `master_key` — source secret key.
- `context` — identifier describing key purpose.
- `length` — desired key size.

Example contexts:

```text
encryption
authentication
```

### Returns

Derived key of exactly the requested length.

### Raises

- `TypeError` for invalid parameter types.
- `ValueError` for empty context.
- `ValueError` for invalid length.

### Example

```python
from cryptocore.kdf.hkdf import derive_key

master_key = b"M" * 32

encryption_key = derive_key(
    master_key,
    "encryption",
    32,
)

authentication_key = derive_key(
    master_key,
    "authentication",
    32,
)

assert (
    encryption_key
    != authentication_key
)
```

### Security considerations

A different context must be used for every cryptographic purpose.

Do not reuse one derived key simultaneously for encryption and authentication.

---

# Module: cryptocore.csprng

Cryptographically secure random generation.

## `generate_random_bytes(num_bytes: int) -> bytes`

Generates random bytes using the operating system CSPRNG.

Internally uses:

```python
os.urandom()
```

### Parameters

- `num_bytes` — required number of random bytes.

### Returns

Random byte sequence.

### Raises

- `ValueError` for invalid size.
- `RuntimeError` if the operating system random source fails.

### Example

```python
from cryptocore.csprng import (
    generate_random_bytes,
)

key = generate_random_bytes(
    16
)

nonce = generate_random_bytes(
    12
)
```

### Security considerations

Do not replace this function with Python's non-cryptographic `random` module.

---

# Module: cryptocore.aead.encrypt_then_mac

Implements authenticated encryption using:

```text
AES-CTR + HMAC-SHA256
```

## `EncryptThenMACAuthenticationError`

Raised when MAC verification fails.

---

## `derive_keys(master_key: bytes) -> tuple[bytes, bytes]`

Derives separate encryption and authentication keys.

Returns:

```text
(encryption_key, mac_key)
```

### Security considerations

Encryption and authentication must use separate working keys.

---

## `compute_tag(mac_key: bytes, authenticated_ciphertext: bytes, aad: bytes) -> bytes`

Calculates HMAC-SHA256 for authenticated ciphertext and associated data.

---

## `encrypt_then_mac(plaintext: bytes, master_key: bytes, aad: bytes = b"") -> bytes`

Encrypts plaintext using AES-CTR and authenticates the result with HMAC-SHA256.

Output contains:

```text
IV || ciphertext || HMAC tag
```

---

## `decrypt_then_verify(data: bytes, master_key: bytes, aad: bytes = b"") -> bytes`

Verifies authentication before releasing plaintext.

### Raises

`EncryptThenMACAuthenticationError` when verification fails.

### Security considerations

Decryption results must not be accepted unless HMAC verification succeeds.

---

# Module: cryptocore.aead.gcm_stream

Streaming support for large AAD values in AES-GCM.

## `ghash_aad_stream(hash_subkey, aad_stream, ciphertext, chunk_size=8192) -> bytes`

Calculates GHASH while reading AAD incrementally.

### Parameters

- `hash_subkey` — GCM hash subkey.
- `aad_stream` — readable binary stream.
- `ciphertext` — ciphertext.
- `chunk_size` — maximum AAD read size.

### Returns

16-byte GHASH result.

### Security considerations

Streaming avoids loading the entire AAD into memory.

---

## `GCMStreamingAAD`

Streaming-AAD GCM interface.

```python
GCMStreamingAAD(
    key: bytes,
    nonce: bytes,
)
```

### `encrypt(plaintext, aad_stream, chunk_size=8192) -> tuple[bytes, bytes]`

Encrypts plaintext while authenticating AAD read incrementally.

### `decrypt(ciphertext, tag, aad_stream, chunk_size=8192) -> bytes`

Authenticates streaming AAD and ciphertext before returning plaintext.

---

# Module: cryptocore.padding

PKCS#7 padding support.

## `pad(data: bytes, block_size: int = 16) -> bytes`

Adds PKCS#7 padding.

### Parameters

- `data` — input data.
- `block_size` — block size from 1 to 255 bytes.

### Returns

Padded data.

### Raises

`ValueError` if block size is outside the valid range.

---

## `unpad(data: bytes, block_size: int = 16) -> bytes`

Validates and removes PKCS#7 padding.

### Raises

`ValueError` when:

- input is empty;
- length is not a multiple of block size;
- padding length is invalid;
- padding bytes are invalid.

---

# Module: cryptocore.iv

IV management.

## `generate_iv() -> bytes`

Generates a random 16-byte IV using the CryptoCore CSPRNG.

---

## `parse_iv(iv_string: str) -> bytes`

Converts hexadecimal IV representation to bytes.

### Raises

`ValueError` for malformed hexadecimal input or incorrect size.

---

## `prepend_iv(iv, ciphertext) -> bytes`

Creates:

```text
IV || ciphertext
```

---

## `split_iv(data) -> tuple[bytes, bytes]`

Splits an encrypted file into:

```text
IV
ciphertext
```

---

# Module: cryptocore.file_io

Binary file operations.

## `read_file(file_path: str) -> bytes`

Reads an entire binary file.

### Raises

- `FileNotFoundError`
- `IsADirectoryError`
- `PermissionError`
- `OSError`

---

## `write_file(file_path: str, data: bytes) -> None`

Writes binary data to a file.

Parent directories are created automatically when necessary.

### Raises

- `PermissionError`
- `IsADirectoryError`
- `OSError`

---

# Module: cryptocore.digest

Hash and HMAC operations used by the `dgst` CLI.

Public functions include:

```text
create_hasher()
parse_hmac_key()
hash_stream()
hash_file()
hmac_stream()
hmac_file()
format_digest_result()
write_digest_result()
read_expected_hmac()
verify_hmac()
digest_main()
```

The module supports:

- SHA-256;
- SHA3-256;
- HMAC-SHA256;
- streaming processing;
- digest output files;
- HMAC verification.

### Security considerations

HMAC verification uses constant-time comparison.

Large files are processed incrementally rather than loaded completely into memory.

---

# Module: cryptocore.derive

Implements the `cryptocore derive` subcommand.

Public functions:

```text
create_derive_parser()
parse_salt()
derive_main()
```

## `parse_salt(salt_string) -> bytes`

Converts hexadecimal salt to bytes.

If no salt is supplied, a random:

```text
16-byte
```

salt is generated.

## `derive_main(argv=None) -> int`

Executes PBKDF2 key derivation from CLI arguments.

Returns:

```text
0 — success
1 — handled error
```

Output format:

```text
KEY_HEX SALT_HEX
```

---

# Module: cryptocore.cli_parser

Parser for AES encryption/decryption CLI operations.

Public functions:

```text
create_parser()
parse_key()
parse_aad()
parse_nonce()
get_arguments()
```

The parser validates:

- AES keys;
- modes;
- IV;
- nonce;
- AAD;
- encryption/decryption operation;
- input/output paths.

---

# Error Handling

CryptoCore uses explicit exceptions for invalid cryptographic parameters and file-system errors.

Common exceptions:

```text
ValueError
TypeError
FileNotFoundError
PermissionError
IsADirectoryError
OSError
AuthenticationError
EncryptThenMACAuthenticationError
```

CLI entry points catch expected operational errors and return non-zero exit codes.

Authentication failures are treated as fatal errors.

---

# Security Summary

CryptoCore follows these rules:

1. Random keys, IVs, nonces and salts are generated using a CSPRNG.
2. GCM authentication is verified before plaintext is accepted.
3. Encrypt-then-MAC verifies HMAC before plaintext is returned.
4. HMAC comparisons use constant-time comparison.
5. Encryption and MAC keys are separated.
6. GCM nonces must not be reused with the same key.
7. CTR/OFB IVs must not be reused with the same key.
8. PBKDF2 uses unique salts and configurable iteration counts.
9. ECB should be used only for testing or compatibility.
10. Secret keys should never be hardcoded into production applications.

---

# Compatibility Notes

CryptoCore is developed and tested with:

```text
Python 3.11
Windows 11
```

Minimum supported Python version:

```text
Python 3.10
```

Primary external dependency:

```text
PyCryptodome
```

External utilities used only for interoperability and verification include:

```text
OpenSSL
sha256sum
sha3sum
NIST Statistical Test Suite
```

If an optional external utility such as OpenSSL is unavailable, the corresponding interoperability test may be skipped while the core CryptoCore test suite continues to run.

## Дополнение Sprint 8: интерфейсы CLI и служебные функции

Ниже приведены дополнительные публичные интерфейсы, обнаруженные при инвентаризации API. Примеры используют только демонстрационные данные.

### `cryptocore.digest_cli`

#### `create_digest_parser() -> argparse.ArgumentParser`

Создаёт парсер команды `cryptocore dgst`. Параметров нет. Возвращает объект `ArgumentParser` с описанием параметров `--algorithm`, `--input`, `--output`, `--hmac`, `--key`, `--verify`. Само создание парсера не читает файлы и не вычисляет хеш. Ошибочные аргументы при последующем разборе вызывают `SystemExit(2)`.

```python
from cryptocore.digest_cli import create_digest_parser
parser = create_digest_parser()
args = parser.parse_args(["--algorithm", "sha256", "--input", "-"])
```

#### `get_digest_arguments(argv=None) -> argparse.Namespace`

Разбирает список строк `argv` (при `None` используется командная строка процесса). Возвращает `Namespace` с полями `algorithm`, `input_file`, `output_file`, `hmac`, `key`, `verify_file`. Требует SHA-256 и ключ при HMAC; без HMAC запрещает `--key` и `--verify`. Ошибки разбора приводят к `SystemExit(2)`, запрос справки — к `SystemExit(0)`. Hex-ключ проверяется отдельно в `parse_hmac_key`. Не сохраняйте реальные ключи в истории команд.

```python
from cryptocore.digest_cli import get_digest_arguments
args = get_digest_arguments(["--algorithm", "sha3-256", "--input", "data.bin"])
assert args.algorithm == "sha3-256"
```

### `cryptocore.main`

#### `get_default_output_name(input_file: str, encrypt: bool) -> str`

Принимает строку пути и признак шифрования. Возвращает путь с добавленным суффиксом `.enc` при `True` или `.dec` при `False`. Не обращается к файловой системе, не проверяет существование файла; при аргументах заявленных типов специальные исключения не предусмотрены. Не предотвращает перезапись существующего файла при последующей записи.

```python
from cryptocore.main import get_default_output_name
assert get_default_output_name("data.bin", True) == "data.bin.enc"
```

#### `get_weak_key_reason(key: bytes) -> str | None`

Принимает байты AES-ключа (для AES-128 — 16 байт). Возвращает текст причины для повторяющихся байтов, прямой или обратной последовательности 00–0F; иначе `None`. Не проверяет длину, не измеряет энтропию и не доказывает криптографическую стойкость ключа. Для правильного типа специальные исключения не предусмотрены; ключ следует предварительно валидировать.

```python
from cryptocore.main import get_weak_key_reason
assert get_weak_key_reason(bytes(16)) is not None
```

#### `warn_if_weak_key(key: bytes) -> None`

Проверяет байты ключа через `get_weak_key_reason`. При наличии причины печатает предупреждение в stderr, не раскрывая значение ключа. Возвращает `None`; не блокирует использование ключа. Для корректных аргументов отдельные исключения не предусмотрены (ошибки вывода могут распространяться). Предпочитайте CSPRNG, а не ключи, придуманные вручную.

```python
from cryptocore.main import warn_if_weak_key
warn_if_weak_key(bytes(16))  # Только демонстрация предупреждения.
```

#### `get_encryption_key(key_string: str | None) -> tuple[bytes, bool]`

Если передана hex-строка, разбирает её как 16-байтовый ключ AES-128 и возвращает `(key, False)`. При `None` генерирует 16 случайных байтов через CSPRNG и возвращает `(key, True)`. `ValueError` при неверном hex или длине; `RuntimeError` при отказе источника случайности. Функция сама не печатает ключ. Сгенерированный ключ должен храниться отдельно от шифротекста.

```python
from cryptocore.main import get_encryption_key
key, generated = get_encryption_key(None)
assert len(key) == 16 and generated
```

#### `encrypt_data(data: bytes, key: bytes, mode: str, aad: bytes = b"") -> tuple[bytes, bytes | None]`

Принимает открытый текст произвольной длины, AES-128 ключ (16 байт), режим `ecb`, `cbc`, `cfb`, `ofb`, `ctr` или `gcm` и необязательные байты AAD (используются только GCM). Возвращает сериализованные зашифрованные данные и IV/nonce либо `None` для ECB. Форматы: ECB — шифротекст с PKCS#7; CBC/CFB/OFB/CTR — 16-байтовый IV и шифротекст (CBC с PKCS#7); GCM — 12-байтовый nonce, шифротекст, 16-байтовый тег. IV/nonce создаются CSPRNG. Возможны `ValueError` при недопустимых размерах, `KeyError` при неподдерживаемом режиме, `TypeError` при неверных типах и `RuntimeError` при отказе CSPRNG. Вне GCM AAD не аутентифицируется. ECB — только для обучения; для аутентифицированного шифрования выбирайте GCM.

```python
from cryptocore.main import encrypt_data, get_encryption_key
key, _ = get_encryption_key(None)
packet, nonce = encrypt_data(b"example", key, "gcm", b"metadata")
assert len(nonce) == 12
```

#### `decrypt_data(data: bytes, key: bytes, mode: str, iv_string: str | None = None, nonce_string: str | None = None, aad: bytes = b"") -> bytes`

Принимает зашифрованный пакет, 16-байтовый AES-ключ, режим, необязательный IV или nonce в hex и байты AAD. Без явного IV/nonce читает его из начала пакета (кроме ECB). При явном IV вход не должен содержать его префикс; при явном GCM nonce вход содержит только шифротекст и тег. Для GCM `iv_string` служит совместимым псевдонимом nonce; `nonce_string` имеет приоритет, но CLI запрещает совместное указание. Возвращает открытый текст. `AuthenticationError` при неверном GCM-теге или AAD; `ValueError` при неверной длине/hex/padding, `KeyError` для неизвестного режима, возможен `TypeError` при неверных типах. GCM проверяет тег до получения открытого текста; другие режимы не обеспечивают целостность.

```python
from cryptocore.main import encrypt_data, decrypt_data, get_encryption_key
key, _ = get_encryption_key(None)
packet, _ = encrypt_data(b"example", key, "gcm", b"metadata")
assert decrypt_data(packet, key, "gcm", aad=b"metadata") == b"example"
```

### `cryptocore.nist_data`

#### `generate_nist_test_file(output_file: pathlib.Path = DEFAULT_OUTPUT_FILE, total_size: int = DEFAULT_TOTAL_SIZE) -> int`

Создаёт бинарный файл случайных данных для статистического тестирования CSPRNG. `output_file` — объект `Path` (по умолчанию `nist_test_data.bin`), `total_size` — положительный размер в байтах (по умолчанию 10 000 000). Пишет порциями до 4096 байт, возвращает число записанных байтов. `ValueError` при неположительном размере; ошибки файловой системы (`OSError` и подклассы) и отказ CSPRNG (`RuntimeError`) распространяются вызывающему коду. Существующий файл перезаписывается; родительский каталог должен существовать. Генерация данных сама по себе не означает прохождение NIST STS.

```python
from pathlib import Path
from cryptocore.nist_data import generate_nist_test_file
assert generate_nist_test_file(Path("rng_sample.bin"), 4096) == 4096
```
