"""AES-GCM: счётчиковое шифрование и аутентификация GHASH по NIST SP 800-38D. Учебная
реализация; не гарантирует защиту от побочных каналов.
"""

from functools import lru_cache, wraps
from secrets import compare_digest

from Crypto.Cipher import AES

from .ecb import validate_key


BLOCK_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16

GF_R = (
    0xE1000000000000000000000000000000
)

COUNTER_MODULUS = 1 << 32


class AuthenticationError(ValueError):
    """Ошибка проверки тега AES-GCM: открытый текст при такой ошибке не возвращается."""


def _to_bytes(
    value,
    name: str,
) -> bytes:
    """Преобразует bytes, bytearray или memoryview в bytes; для остальных типов вызывает
    TypeError с именем параметра.
    """
    if not isinstance(
        value,
        (
            bytes,
            bytearray,
            memoryview,
        ),
    ):
        raise TypeError(
            f"{name} должен быть "
            "байтовой строкой."
        )

    return bytes(value)


def xor_bytes(
    first: bytes,
    second: bytes,
) -> bytes:
    """Возвращает побайтовый XOR двух последовательностей одинаковой длины; при
    различной длине вызывает ValueError.
    """
    if len(first) != len(second):
        raise ValueError(
            "Для XOR длины блоков "
            "должны совпадать."
        )

    return bytes(
        a ^ b
        for a, b
        in zip(first, second)
    )


def gf_multiply(
    x: int,
    y: int,
) -> int:


    """Вычисляет произведение двух 128-битных целых чисел в GF(2^128) по правилам GHASH.
    Неверные типы вызывают TypeError, выход за диапазон — ValueError.
    """
    if not isinstance(
        x,
        int,
    ):
        raise TypeError(
            "x должен быть целым числом."
        )

    if not isinstance(
        y,
        int,
    ):
        raise TypeError(
            "y должен быть целым числом."
        )

    if not (
        0 <= x < (1 << 128)
    ):
        raise ValueError(
            "x должен помещаться в 128 бит."
        )

    if not (
        0 <= y < (1 << 128)
    ):
        raise ValueError(
            "y должен помещаться в 128 бит."
        )

    z = 0
    v = y

    for bit_index in range(128):
        bit = (
            x
            >> (
                127
                - bit_index
            )
        ) & 1

        if bit:
            z ^= v

        if v & 1:
            v = (
                v >> 1
            ) ^ GF_R

        else:
            v >>= 1

    return z


@lru_cache(maxsize=128)
def _build_gf_multiplication_table(
    multiplier: int,
) -> tuple[tuple[int, ...], ...]:

    """Строит таблицу произведений 32 четырёхбитных позиций на multiplier. Кеш
    удерживает до 128 таблиц, включая материал, зависящий от ключа. Неверный тип или
    диапазон вызывает TypeError или ValueError.
    """
    if not isinstance(
        multiplier,
        int,
    ):
        raise TypeError(
            "multiplier должен быть "
            "целым числом."
        )

    if not (
        0
        <= multiplier
        < (1 << 128)
    ):
        raise ValueError(
            "multiplier должен "
            "помещаться в 128 бит."
        )

    table = []

    for nibble_index in range(32):
        shift = (
            31 - nibble_index
        ) * 4

        row = []

        for value in range(16):
            positioned_value = (
                value << shift
            )

            row.append(
                gf_multiply(
                    positioned_value,
                    multiplier,
                )
            )

        table.append(
            tuple(row)
        )

    return tuple(table)


def gf_multiply_precomputed(
    x: int,
    y: int,
) -> int:

    """Вычисляет произведение x и y в GF(2^128) с помощью кешированной таблицы. Оба
    аргумента — целые числа от 0 до 2^128-1. Не гарантирует постоянное время
    выполнения.
    """
    if not isinstance(
        x,
        int,
    ):
        raise TypeError(
            "x должен быть целым числом."
        )

    if not isinstance(
        y,
        int,
    ):
        raise TypeError(
            "y должен быть целым числом."
        )

    if not (
        0 <= x < (1 << 128)
    ):
        raise ValueError(
            "x должен помещаться в 128 бит."
        )

    if not (
        0 <= y < (1 << 128)
    ):
        raise ValueError(
            "y должен помещаться в 128 бит."
        )

    table = (
        _build_gf_multiplication_table(
            y
        )
    )

    result = 0

    for nibble_index in range(32):
        shift = (
            31 - nibble_index
        ) * 4

        nibble = (
            x >> shift
        ) & 0xF

        result ^= (
            table[
                nibble_index
            ][
                nibble
            ]
        )

    return result


def _ghash_blocks(
    state: int,
    hash_subkey: int,
    data: bytes,
) -> int:


    """Обновляет целочисленное состояние GHASH для data, дополняя последний неполный
    16-байтовый блок нулями. Возвращает новое состояние.
    """
    for offset in range(
        0,
        len(data),
        BLOCK_SIZE,
    ):
        block = data[
            offset:
            offset + BLOCK_SIZE
        ]

        if len(block) < BLOCK_SIZE:
            block = (
                block
                + b"\x00"
                * (
                    BLOCK_SIZE
                    - len(block)
                )
            )

        block_value = int.from_bytes(
            block,
            byteorder="big",
        )

        state = gf_multiply_precomputed(
            state ^ block_value,
            hash_subkey,
        )

    return state

def _clear_ghash_cache_after(function):
    """Очищает кеш GHASH после завершения операции."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        """Выполняет операцию с обязательной очисткой кеша."""
        try:
            return function(*args, **kwargs)
        finally:
            _build_gf_multiplication_table.cache_clear()

    return wrapper

@_clear_ghash_cache_after

def ghash(
    hash_subkey: bytes,
    aad: bytes = b"",
    ciphertext: bytes = b"",
) -> bytes:


    """Вычисляет 16-байтовый GHASH для AAD и шифротекста с 16-байтовым hash_subkey,
    включая блок их битовых длин. Неверные типы вызывают TypeError, неверный размер
    или превышение допустимой длины — ValueError.
    """
    hash_subkey = _to_bytes(
        hash_subkey,
        "Hash subkey",
    )

    aad = _to_bytes(
        aad,
        "AAD",
    )

    ciphertext = _to_bytes(
        ciphertext,
        "Ciphertext",
    )

    if len(hash_subkey) != BLOCK_SIZE:
        raise ValueError(
            "Hash subkey должен иметь "
            "длину 16 байт."
        )

    max_length = (
        ((1 << 64) - 1)
        // 8
    )

    if len(aad) > max_length:
        raise ValueError(
            "AAD слишком большой."
        )

    if len(ciphertext) > max_length:
        raise ValueError(
            "Ciphertext слишком большой."
        )

    h = int.from_bytes(
        hash_subkey,
        byteorder="big",
    )

    state = 0

    state = _ghash_blocks(
        state,
        h,
        aad,
    )

    state = _ghash_blocks(
        state,
        h,
        ciphertext,
    )

    length_block = (
        (
            len(aad) * 8
        ).to_bytes(
            8,
            byteorder="big",
        )
        + (
            len(ciphertext) * 8
        ).to_bytes(
            8,
            byteorder="big",
        )
    )

    state = _ghash_blocks(
        state,
        h,
        length_block,
    )

    return state.to_bytes(
        BLOCK_SIZE,
        byteorder="big",
    )


def increment_counter32(
    counter: bytes,
) -> bytes:

    """Увеличивает младшие 32 бита 16-байтового счётчика по модулю 2^32, сохраняя первые
    12 байт. При неправильном типе или длине вызывает TypeError или ValueError.
    """
    counter = _to_bytes(
        counter,
        "Counter",
    )

    if len(counter) != BLOCK_SIZE:
        raise ValueError(
            "Счётчик должен иметь "
            "длину 16 байт."
        )

    prefix = counter[:12]

    value = int.from_bytes(
        counter[12:],
        byteorder="big",
    )

    value = (
        value + 1
    ) % COUNTER_MODULUS

    return (
        prefix
        + value.to_bytes(
            4,
            byteorder="big",
        )
    )


def _gctr(
    cipher,
    initial_counter: bytes,
    data: bytes,
) -> bytes:


    """Применяет AES к последовательности счётчиков и выполняет XOR с data, включая
    неполный блок. Возвращает данные той же длины. Отклоняет число блоков, не меньшее
    2^32.
    """
    data = _to_bytes(
        data,
        "Data",
    )

    if not data:
        return b""

    block_count = (
        len(data)
        + BLOCK_SIZE
        - 1
    ) // BLOCK_SIZE

    if block_count > COUNTER_MODULUS - 2:
        raise ValueError(
            "Слишком большой объём "
            "данных для GCM counter."
        )

    counter = initial_counter

    result = []

    for offset in range(
        0,
        len(data),
        BLOCK_SIZE,
    ):
        block = data[
            offset:
            offset + BLOCK_SIZE
        ]

        keystream = cipher.encrypt(
            counter
        )

        encrypted_block = xor_bytes(
            block,
            keystream[
                :len(block)
            ],
        )

        result.append(
            encrypted_block
        )

        counter = increment_counter32(
            counter
        )

    return b"".join(
        result
    )


def _derive_j0(
    hash_subkey: bytes,
    nonce: bytes,
) -> bytes:

    """Формирует начальный блок J0 из nonce: для 12 байт добавляет 32-битную единицу,
    иначе применяет GHASH. Пустой nonce вызывает ValueError.
    """
    nonce = _to_bytes(
        nonce,
        "Nonce",
    )

    if not nonce:
        raise ValueError(
            "Nonce не может быть пустым."
        )

    if len(nonce) == NONCE_SIZE:
        return (
            nonce
            + b"\x00\x00\x00\x01"
        )

    return ghash(
        hash_subkey,
        b"",
        nonce,
    )


class GCM:

    """Объект AES-128-GCM с заданными key и nonce, 16-байтовым тегом и поддержкой AAD.
    Для каждого нового сообщения нужен уникальный nonce при данном ключе; повторный
    вызов encrypt с тем же объектом небезопасен.
    """
    def __init__(
        self,
        key: bytes,
        nonce: bytes,
    ):
        """Проверяет 16-байтовый ключ и непустой nonce, вычисляет подключ GHASH и J0.
        Рекомендуемая длина nonce — 12 байт. Неверные параметры вызывают TypeError
        или ValueError.
        """
        key = _to_bytes(
            key,
            "Key",
        )

        nonce = _to_bytes(
            nonce,
            "Nonce",
        )

        validate_key(
            key
        )

        if not nonce:
            raise ValueError(
                "Nonce не может быть пустым."
            )

        self.key = key
        self.nonce = nonce


        self._cipher = AES.new(
            key,
            AES.MODE_ECB,
        )

        self._hash_subkey = (
            self._cipher.encrypt(
                b"\x00" * BLOCK_SIZE
            )
        )


        self._j0 = _derive_j0(
            self._hash_subkey,
            nonce,
        )

    def _authentication_tag(
        self,
        aad: bytes,
        ciphertext: bytes,
    ) -> bytes:
        """Вычисляет 16-байтовый тег как XOR AES(J0) и GHASH от AAD и шифротекста."""
        authentication_data = ghash(
            self._hash_subkey,
            aad,
            ciphertext,
        )

        tag_mask = (
            self._cipher.encrypt(
                self._j0
            )
        )

        return xor_bytes(
            tag_mask,
            authentication_data,
        )

    def encrypt(
        self,
        plaintext: bytes,
        aad: bytes = b"",
    ) -> tuple[bytes, bytes]:
        """Шифрует plaintext, аутентифицирует aad и возвращает пару (ciphertext, tag).
        AAD не шифруется. Не используйте повторно пару ключ/nonce для нового
        сообщения.
        """
        plaintext = _to_bytes(
            plaintext,
            "Plaintext",
        )

        aad = _to_bytes(
            aad,
            "AAD",
        )

        initial_counter = (
            increment_counter32(
                self._j0
            )
        )

        ciphertext = _gctr(
            self._cipher,
            initial_counter,
            plaintext,
        )

        tag = self._authentication_tag(
            aad,
            ciphertext,
        )

        return (
            ciphertext,
            tag,
        )

    def decrypt(
        self,
        ciphertext: bytes,
        tag: bytes,
        aad: bytes = b"",
    ) -> bytes:
        """Проверяет 16-байтовый tag через compare_digest до вычисления открытого
        текста. Возвращает plaintext только при совпадении; иначе вызывает
        AuthenticationError. Для проверки требуется исходный AAD.
        """
        ciphertext = _to_bytes(
            ciphertext,
            "Ciphertext",
        )

        tag = _to_bytes(
            tag,
            "Authentication tag",
        )

        aad = _to_bytes(
            aad,
            "AAD",
        )

        if len(tag) != TAG_SIZE:
            raise AuthenticationError(
                "Authentication failed: "
                "некорректная длина tag."
            )

        expected_tag = (
            self._authentication_tag(
                aad,
                ciphertext,
            )
        )

        if not compare_digest(
            tag,
            expected_tag,
        ):
            raise AuthenticationError(
                "Authentication failed: "
                "AAD mismatch or "
                "ciphertext/tag tampered."
            )

        initial_counter = (
            increment_counter32(
                self._j0
            )
        )

        return _gctr(
            self._cipher,
            initial_counter,
            ciphertext,
        )


def encrypt_gcm(
    data: bytes,
    key: bytes,
    nonce: bytes,
    aad: bytes = b"",
) -> tuple[bytes, bytes]:
    """Шифрует data с 16-байтовым ключом, непустым уникальным nonce и необязательным
    AAD. Возвращает (ciphertext, tag); nonce в результат не включён.
    """
    gcm = GCM(
        key,
        nonce,
    )

    return gcm.encrypt(
        data,
        aad,
    )


def decrypt_gcm(
    data: bytes,
    tag: bytes,
    key: bytes,
    nonce: bytes,
    aad: bytes = b"",
) -> bytes:
    """Проверяет tag для data, key, nonce и aad, затем возвращает открытый текст. При
    неверном теге вызывает AuthenticationError; при неверных параметрах — TypeError
    или ValueError.
    """
    gcm = GCM(
        key,
        nonce,
    )

    return gcm.decrypt(
        data,
        tag,
        aad,
    )