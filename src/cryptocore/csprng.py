"""Генерация криптографически стойких случайных байтов средствами ОС.
"""

import os


def generate_random_bytes(num_bytes: int) -> bytes:
    """Возвращает num_bytes случайных байтов из os.urandom. Размер должен быть
    положительным целым числом; неверный тип вызывает TypeError, неверный размер —
    ValueError, ошибка ОС — RuntimeError.
    """
    if not isinstance(num_bytes, int):
        raise TypeError(
            "Количество случайных байтов "
            "должно быть целым числом."
        )

    if num_bytes <= 0:
        raise ValueError(
            "Количество случайных байтов "
            "должно быть больше нуля."
        )

    try:
        return os.urandom(num_bytes)

    except OSError as error:
        raise RuntimeError(
            "Не удалось получить криптографически "
            "стойкие случайные данные от "
            "операционной системы."
        ) from error