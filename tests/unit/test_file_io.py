from pathlib import Path

import pytest

from cryptocore.file_io import (
    read_file,
    write_file,
)


def test_read_file_binary_data(
    tmp_path,
):
    file_path = (
        tmp_path
        / "input.bin"
    )

    expected = (
        b"\x00\x01\x02"
        b"CryptoCore"
        b"\xff"
    )

    file_path.write_bytes(
        expected
    )

    result = read_file(
        str(file_path)
    )

    assert result == expected


def test_read_file_missing_file(
    tmp_path,
):
    file_path = (
        tmp_path
        / "missing.bin"
    )

    with pytest.raises(
        FileNotFoundError,
        match="Входной файл не найден",
    ):
        read_file(
            str(file_path)
        )


def test_read_file_rejects_directory(
    tmp_path,
):
    with pytest.raises(
        IsADirectoryError,
        match="не является файлом",
    ):
        read_file(
            str(tmp_path)
        )


def test_read_file_permission_error(
    tmp_path,
    monkeypatch,
):
    file_path = (
        tmp_path
        / "protected.bin"
    )

    file_path.write_bytes(
        b"secret"
    )

    def raise_permission_error(
        self,
        *args,
        **kwargs,
    ):
        raise PermissionError(
            "access denied"
        )

    monkeypatch.setattr(
        Path,
        "open",
        raise_permission_error,
    )

    with pytest.raises(
        PermissionError,
        match="Нет прав на чтение",
    ):
        read_file(
            str(file_path)
        )


def test_read_file_os_error(
    tmp_path,
    monkeypatch,
):
    file_path = (
        tmp_path
        / "broken.bin"
    )

    file_path.write_bytes(
        b"data"
    )

    def raise_os_error(
        self,
        *args,
        **kwargs,
    ):
        raise OSError(
            "read failure"
        )

    monkeypatch.setattr(
        Path,
        "open",
        raise_os_error,
    )

    with pytest.raises(
        OSError,
        match="Ошибка при чтении",
    ):
        read_file(
            str(file_path)
        )


def test_write_file_binary_data(
    tmp_path,
):
    file_path = (
        tmp_path
        / "output.bin"
    )

    data = (
        b"\x00\x01"
        b"CryptoCore"
        b"\xfe\xff"
    )

    write_file(
        str(file_path),
        data,
    )

    assert file_path.exists()
    assert (
        file_path.read_bytes()
        == data
    )


def test_write_file_creates_parent_directories(
    tmp_path,
):
    file_path = (
        tmp_path
        / "level1"
        / "level2"
        / "output.bin"
    )

    write_file(
        str(file_path),
        b"test-data",
    )

    assert file_path.exists()

    assert (
        file_path.read_bytes()
        == b"test-data"
    )


def test_write_file_permission_error(
    tmp_path,
    monkeypatch,
):
    file_path = (
        tmp_path
        / "protected.bin"
    )

    def raise_permission_error(
        self,
        *args,
        **kwargs,
    ):
        raise PermissionError(
            "access denied"
        )

    monkeypatch.setattr(
        Path,
        "open",
        raise_permission_error,
    )

    with pytest.raises(
        PermissionError,
        match="Нет прав на запись",
    ):
        write_file(
            str(file_path),
            b"secret",
        )


def test_write_file_directory_error(
    tmp_path,
    monkeypatch,
):
    file_path = (
        tmp_path
        / "directory"
    )

    file_path.mkdir()

    def raise_directory_error(
        self,
        *args,
        **kwargs,
    ):
        raise IsADirectoryError(
            "is directory"
        )

    monkeypatch.setattr(
        Path,
        "open",
        raise_directory_error,
    )

    with pytest.raises(
        IsADirectoryError,
        match="является папкой",
    ):
        write_file(
            str(file_path),
            b"data",
        )


def test_write_file_os_error(
    tmp_path,
    monkeypatch,
):
    file_path = (
        tmp_path
        / "broken.bin"
    )

    def raise_os_error(
        self,
        *args,
        **kwargs,
    ):
        raise OSError(
            "write failure"
        )

    monkeypatch.setattr(
        Path,
        "open",
        raise_os_error,
    )

    with pytest.raises(
        OSError,
        match="Ошибка при записи",
    ):
        write_file(
            str(file_path),
            b"data",
        )