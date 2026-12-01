from types import SimpleNamespace

import pytest

import cryptocore.main as main_module


KEY = b"K" * 16


def test_get_default_output_name_encrypt():
    assert (
        main_module.get_default_output_name(
            "file.txt",
            True,
        )
        == "file.txt.enc"
    )


def test_get_default_output_name_decrypt():
    assert (
        main_module.get_default_output_name(
            "file.enc",
            False,
        )
        == "file.enc.dec"
    )


@pytest.mark.parametrize(
    (
        "key",
        "expected",
    ),
    [
        (
            b"\x00" * 16,
            "повторяющегося байта",
        ),
        (
            bytes(range(16)),
            "последовательные",
        ),
        (
            bytes(range(15, -1, -1)),
            "обратную",
        ),
        (
            b"0123456789ABCDEF",
            None,
        ),
    ],
)
def test_get_weak_key_reason(
    key,
    expected,
):
    result = (
        main_module
        .get_weak_key_reason(
            key
        )
    )

    if expected is None:
        assert result is None
    else:
        assert expected in result


def test_warn_if_weak_key(
    capsys,
):
    main_module.warn_if_weak_key(
        b"\x00" * 16
    )

    captured = capsys.readouterr()

    assert (
        "[WARNING]"
        in captured.err
    )


def test_warn_if_normal_key_silent(
    capsys,
):
    main_module.warn_if_weak_key(
        b"0123456789ABCDEF"
    )

    captured = capsys.readouterr()

    assert captured.err == ""


def test_get_encryption_key_provided(
    monkeypatch,
):
    expected = b"A" * 16

    monkeypatch.setattr(
        main_module,
        "parse_key",
        lambda value: expected,
    )

    key, generated = (
        main_module
        .get_encryption_key(
            "0011"
        )
    )

    assert key == expected
    assert generated is False


def test_get_encryption_key_generated(
    monkeypatch,
):
    expected = b"B" * 16

    monkeypatch.setattr(
        main_module,
        "generate_random_bytes",
        lambda size: expected,
    )

    key, generated = (
        main_module
        .get_encryption_key(
            None
        )
    )

    assert key == expected
    assert generated is True


def test_encrypt_data_ecb(
    monkeypatch,
):
    monkeypatch.setattr(
        main_module,
        "encrypt_ecb",
        lambda data, key: b"encrypted",
    )

    result, iv = (
        main_module.encrypt_data(
            data=b"plain",
            key=KEY,
            mode="ecb",
        )
    )

    assert result == b"encrypted"
    assert iv is None


def test_encrypt_data_gcm(
    monkeypatch,
):
    nonce = b"N" * 12

    monkeypatch.setattr(
        main_module,
        "generate_random_bytes",
        lambda size: nonce,
    )

    monkeypatch.setattr(
        main_module,
        "encrypt_gcm",
        lambda data, key, nonce, aad: (
            b"ciphertext",
            b"T" * 16,
        ),
    )

    result, returned_nonce = (
        main_module.encrypt_data(
            data=b"plain",
            key=KEY,
            mode="gcm",
            aad=b"aad",
        )
    )

    assert returned_nonce == nonce

    assert result == (
        nonce
        + b"ciphertext"
        + b"T" * 16
    )


def test_encrypt_data_regular_mode(
    monkeypatch,
):
    iv = b"I" * 16

    monkeypatch.setattr(
        main_module,
        "generate_iv",
        lambda: iv,
    )

    monkeypatch.setitem(
        main_module.ENCRYPT_FUNCTIONS,
        "cbc",
        lambda data, key, iv: (
            b"ciphertext"
        ),
    )

    result, returned_iv = (
        main_module.encrypt_data(
            data=b"plain",
            key=KEY,
            mode="cbc",
        )
    )

    assert returned_iv == iv

    assert result == (
        iv
        + b"ciphertext"
    )


def test_decrypt_data_ecb(
    monkeypatch,
):
    monkeypatch.setattr(
        main_module,
        "decrypt_ecb",
        lambda data, key: b"plain",
    )

    result = main_module.decrypt_data(
        data=b"cipher",
        key=KEY,
        mode="ecb",
    )

    assert result == b"plain"


def test_decrypt_data_gcm_explicit_nonce(
    monkeypatch,
):
    nonce = b"N" * 12
    tag = b"T" * 16

    monkeypatch.setattr(
        main_module,
        "parse_nonce",
        lambda value: nonce,
    )

    monkeypatch.setattr(
        main_module,
        "decrypt_gcm",
        lambda **kwargs: b"plain",
    )

    result = main_module.decrypt_data(
        data=b"ciphertext" + tag,
        key=KEY,
        mode="gcm",
        nonce_string="00",
        aad=b"aad",
    )

    assert result == b"plain"


def test_decrypt_data_gcm_explicit_nonce_too_short(
    monkeypatch,
):
    monkeypatch.setattr(
        main_module,
        "parse_nonce",
        lambda value: b"N" * 12,
    )

    with pytest.raises(
        ValueError,
        match="слишком короткий",
    ):
        main_module.decrypt_data(
            data=b"short",
            key=KEY,
            mode="gcm",
            nonce_string="00",
        )


def test_decrypt_data_gcm_embedded_nonce(
    monkeypatch,
):
    nonce = b"N" * 12
    ciphertext = b"cipher"
    tag = b"T" * 16

    received = {}

    def fake_decrypt_gcm(
        **kwargs,
    ):
        received.update(
            kwargs
        )

        return b"plain"

    monkeypatch.setattr(
        main_module,
        "decrypt_gcm",
        fake_decrypt_gcm,
    )

    result = main_module.decrypt_data(
        data=(
            nonce
            + ciphertext
            + tag
        ),
        key=KEY,
        mode="gcm",
        aad=b"aad",
    )

    assert result == b"plain"

    assert received["nonce"] == nonce
    assert received["tag"] == tag
    assert (
        received["data"]
        == ciphertext
    )


def test_decrypt_data_gcm_embedded_too_short():
    with pytest.raises(
        ValueError,
        match="GCM-файл слишком короткий",
    ):
        main_module.decrypt_data(
            data=b"short",
            key=KEY,
            mode="gcm",
        )


def test_decrypt_data_explicit_iv(
    monkeypatch,
):
    iv = b"I" * 16

    monkeypatch.setattr(
        main_module,
        "parse_iv",
        lambda value: iv,
    )

    monkeypatch.setitem(
        main_module.DECRYPT_FUNCTIONS,
        "cbc",
        lambda data, key, iv: b"plain",
    )

    result = main_module.decrypt_data(
        data=b"cipher",
        key=KEY,
        mode="cbc",
        iv_string="00",
    )

    assert result == b"plain"


def test_decrypt_data_iv_from_file(
    monkeypatch,
):
    iv = b"I" * 16

    monkeypatch.setattr(
        main_module,
        "split_iv",
        lambda data: (
            iv,
            b"cipher",
        ),
    )

    monkeypatch.setitem(
        main_module.DECRYPT_FUNCTIONS,
        "cbc",
        lambda data, key, iv: b"plain",
    )

    result = main_module.decrypt_data(
        data=b"file-data",
        key=KEY,
        mode="cbc",
    )

    assert result == b"plain"


def test_main_dispatches_digest(
    monkeypatch,
):
    monkeypatch.setattr(
        main_module.sys,
        "argv",
        [
            "cryptocore",
            "dgst",
            "--test",
        ],
    )

    monkeypatch.setattr(
        main_module,
        "digest_main",
        lambda argv: 17,
    )

    assert main_module.main() == 17


def test_main_dispatches_derive(
    monkeypatch,
):
    monkeypatch.setattr(
        main_module.sys,
        "argv",
        [
            "cryptocore",
            "derive",
            "--test",
        ],
    )

    monkeypatch.setattr(
        main_module,
        "derive_main",
        lambda argv: 18,
    )

    assert main_module.main() == 18


def test_main_encrypt_generated_key(
    monkeypatch,
    capsys,
):
    args = SimpleNamespace(
        encrypt=True,
        key=None,
        aad=None,
        input_file="input.bin",
        mode="cbc",
        output_file=None,
        iv=None,
        nonce=None,
    )

    monkeypatch.setattr(
        main_module.sys,
        "argv",
        ["cryptocore"],
    )

    monkeypatch.setattr(
        main_module,
        "get_arguments",
        lambda: args,
    )

    monkeypatch.setattr(
        main_module,
        "get_encryption_key",
        lambda value: (
            KEY,
            True,
        ),
    )

    monkeypatch.setattr(
        main_module,
        "parse_aad",
        lambda value: b"",
    )

    monkeypatch.setattr(
        main_module,
        "read_file",
        lambda path: b"plain",
    )

    monkeypatch.setattr(
        main_module,
        "encrypt_data",
        lambda **kwargs: (
            b"encrypted",
            b"I" * 16,
        ),
    )

    written = {}

    def fake_write_file(
        file_path,
        data,
    ):
        written["path"] = file_path
        written["data"] = data

    monkeypatch.setattr(
        main_module,
        "write_file",
        fake_write_file,
    )

    result = main_module.main()

    captured = capsys.readouterr()

    assert result == 0

    assert written == {
        "path": "input.bin.enc",
        "data": b"encrypted",
    }

    assert (
        "Generated random key"
        in captured.out
    )

    assert "IV:" in captured.out


def test_main_encrypt_gcm_prints_nonce(
    monkeypatch,
    capsys,
):
    args = SimpleNamespace(
        encrypt=True,
        key="0011",
        aad=None,
        input_file="input.bin",
        mode="gcm",
        output_file="output.bin",
        iv=None,
        nonce=None,
    )

    monkeypatch.setattr(
        main_module.sys,
        "argv",
        ["cryptocore"],
    )

    monkeypatch.setattr(
        main_module,
        "get_arguments",
        lambda: args,
    )

    monkeypatch.setattr(
        main_module,
        "get_encryption_key",
        lambda value: (
            KEY,
            False,
        ),
    )

    monkeypatch.setattr(
        main_module,
        "warn_if_weak_key",
        lambda key: None,
    )

    monkeypatch.setattr(
        main_module,
        "parse_aad",
        lambda value: b"",
    )

    monkeypatch.setattr(
        main_module,
        "read_file",
        lambda path: b"plain",
    )

    monkeypatch.setattr(
        main_module,
        "encrypt_data",
        lambda **kwargs: (
            b"encrypted",
            b"N" * 12,
        ),
    )

    monkeypatch.setattr(
        main_module,
        "write_file",
        lambda **kwargs: None,
    )

    assert main_module.main() == 0

    captured = capsys.readouterr()

    assert "Nonce:" in captured.out


def test_main_decrypt(
    monkeypatch,
):
    args = SimpleNamespace(
        encrypt=False,
        key="0011",
        aad=None,
        input_file="input.bin",
        mode="cbc",
        output_file="output.bin",
        iv=None,
        nonce=None,
    )

    monkeypatch.setattr(
        main_module.sys,
        "argv",
        ["cryptocore"],
    )

    monkeypatch.setattr(
        main_module,
        "get_arguments",
        lambda: args,
    )

    monkeypatch.setattr(
        main_module,
        "parse_key",
        lambda value: KEY,
    )

    monkeypatch.setattr(
        main_module,
        "warn_if_weak_key",
        lambda key: None,
    )

    monkeypatch.setattr(
        main_module,
        "parse_aad",
        lambda value: b"",
    )

    monkeypatch.setattr(
        main_module,
        "read_file",
        lambda path: b"cipher",
    )

    monkeypatch.setattr(
        main_module,
        "decrypt_data",
        lambda **kwargs: b"plain",
    )

    written = {}

    def fake_write_file(
        file_path,
        data,
    ):
        written["path"] = file_path
        written["data"] = data

    monkeypatch.setattr(
        main_module,
        "write_file",
        fake_write_file,
    )

    assert main_module.main() == 0

    assert written == {
        "path": "output.bin",
        "data": b"plain",
    }


def test_main_handles_authentication_error(
    monkeypatch,
    capsys,
):
    args = SimpleNamespace(
        encrypt=False,
        key="0011",
        aad=None,
        input_file="input.bin",
        mode="gcm",
        output_file="output.bin",
        iv=None,
        nonce=None,
    )

    monkeypatch.setattr(
        main_module.sys,
        "argv",
        ["cryptocore"],
    )

    monkeypatch.setattr(
        main_module,
        "get_arguments",
        lambda: args,
    )

    monkeypatch.setattr(
        main_module,
        "parse_key",
        lambda value: KEY,
    )

    monkeypatch.setattr(
        main_module,
        "warn_if_weak_key",
        lambda key: None,
    )

    monkeypatch.setattr(
        main_module,
        "parse_aad",
        lambda value: b"",
    )

    monkeypatch.setattr(
        main_module,
        "read_file",
        lambda path: b"cipher",
    )

    def raise_authentication_error(
        **kwargs,
    ):
        raise main_module.AuthenticationError(
            "authentication failed"
        )

    monkeypatch.setattr(
        main_module,
        "decrypt_data",
        raise_authentication_error,
    )

    result = main_module.main()

    captured = capsys.readouterr()

    assert result == 1
    assert "[ERROR]" in captured.err


def test_main_handles_regular_error(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        main_module.sys,
        "argv",
        ["cryptocore"],
    )

    def raise_error():
        raise ValueError(
            "bad input"
        )

    monkeypatch.setattr(
        main_module,
        "get_arguments",
        raise_error,
    )

    result = main_module.main()

    captured = capsys.readouterr()

    assert result == 1
    assert "bad input" in captured.err