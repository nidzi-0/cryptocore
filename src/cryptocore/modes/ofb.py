"""Режим AES-128 OFB с обратной связью по выходу AES; не обеспечивает аутентификацию.
"""

from Crypto.Cipher import AES

from .cbc import xor_bytes, validate_iv
from .ecb import validate_key


BLOCK_SIZE = 16


def process_ofb(data: bytes, key: bytes, iv: bytes) -> bytes:
    """Объединяет data с потоком AES-OFB через XOR; используется при шифровании и
    расшифровании. Ключ и IV должны иметь длину 16 байт; повторное использование пары
    key/iv для шифрования недопустимо.
    """
    validate_key(key)
    validate_iv(iv)

    # Используем AES только для шифрования блоков.
    cipher = AES.new(key, AES.MODE_ECB)

    result_blocks = []

    # Первым входным блоком AES является IV.
    feedback = iv

    for offset in range(0, len(data), BLOCK_SIZE):
        data_block = data[offset:offset + BLOCK_SIZE]

        # Получаем следующий блок потока байтов.
        feedback = cipher.encrypt(feedback)

        # Для неполного блока берём только нужные байты.
        keystream = feedback[:len(data_block)]

        # Объединяем исходные данные с потоком через XOR.
        result_block = xor_bytes(data_block, keystream)

        result_blocks.append(result_block)

    return b"".join(result_blocks)


def encrypt_ofb(data: bytes, key: bytes, iv: bytes) -> bytes:
    """Шифрует data в AES-128 OFB с 16-байтовыми key и iv. Возвращает шифротекст той же
    длины. Не повторяйте IV с тем же ключом.
    """
    return process_ofb(data, key, iv)


def decrypt_ofb(data: bytes, key: bytes, iv: bytes) -> bytes:
    """Расшифровывает data в AES-128 OFB с исходными key и iv; возвращает открытый текст
    без проверки подлинности.
    """
    return process_ofb(data, key, iv)