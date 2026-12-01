"""Генерация, разбор и хранение 16-байтовых векторов инициализации AES.
"""

from .csprng import generate_random_bytes


IV_SIZE = 16


def generate_iv() -> bytes:
    """Возвращает случайный 16-байтовый IV, полученный из CSPRNG операционной системы.
    """
    return generate_random_bytes(IV_SIZE)


def parse_iv(iv_string: str) -> bytes:
    """Преобразует hex-строку iv_string в 16-байтовый IV. При неверном формате или длине
    вызывает ValueError.
    """
    try:
        iv = bytes.fromhex(iv_string)

    except ValueError as error:
        raise ValueError(
            "IV должен быть корректной "
            "шестнадцатеричной строкой."
        ) from error

    if len(iv) != IV_SIZE:
        raise ValueError(
            "IV должен иметь длину ровно 16 байт "
            "(32 шестнадцатеричных символа)."
        )

    return iv


def prepend_iv(
    iv: bytes,
    ciphertext: bytes
) -> bytes:
    """Возвращает IV и шифротекст в формате IV || ciphertext. При длине IV, отличной от 16
    байт, вызывает ValueError.
    """
    if len(iv) != IV_SIZE:
        raise ValueError(
            "IV должен иметь длину ровно 16 байт."
        )

    return iv + ciphertext


def split_iv(
    data: bytes
) -> tuple[bytes, bytes]:
    """Разделяет data на 16-байтовый IV и оставшийся шифротекст. Если данных меньше 16
    байт, вызывает ValueError.
    """
    if len(data) < IV_SIZE:
        raise ValueError(
            "Зашифрованный файл слишком короткий: "
            "невозможно прочитать 16-байтовый IV."
        )

    iv = data[:IV_SIZE]
    ciphertext = data[IV_SIZE:]

    return iv, ciphertext